# src/modules/capture.py

# Copyright (C) 2026 ISURKI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Fast capture mode (1 Hz by default) started by an MQTT command.

Keeps the capture state (/capture/state.json), the data file
(/capture/cap_<id>.bin), parses the CAPTURE commands and gives the two
asyncio tasks in main.py (sampling and publishing) what they need. It
doesn't import main.py and touches no hardware, so it can be tested on
CPython with stubs.

Each record is the binary IsurlogLPP payload of one sample:
[0, "addUnixTime", ts] + one Modbus item per channel, i.e. 6 + 4 * channels
bytes. Records have a fixed size for the whole capture and increasing
timestamps, so record i is at offset i * rec_size and a time range can be
found with a binary search.
"""

import os
import json
import time
import binascii
import asyncio
from modules import utils

CAPTURE_DIR = "/capture"
STATE_NAME = "state.json"
STATE_TMP_NAME = "state.tmp"

DEFAULT_DURATION_S = 172800        # 48 h
DEFAULT_PERIOD_S = 1
MAX_CHANNELS = 4                   # More than 4 Modbus reads don't fit in 1 s
TS_BYTES = 6                       # [0, addUnixTime, ts] -> 1 + 1 + 4 bytes
CHANNEL_BYTES = 4                  # [ch, addModbus(Generic)Input, v] -> 1 + 1 + 2 bytes
RESERVE_BYTES = 200 * 1024         # Kept free for dynamic_config and logs
FLUSH_EVERY = 30                   # Records kept in RAM before appending them to the file
PUBLISH_WINDOW_MS = 30000          # One publishing window every 30 s
SLM_MAX_PAYLOAD_CHARS = 1000       # Hex characters per MQTT message (the SLM takes up to 1024)
BACKLOG_MSGS_PER_WINDOW = 5        # Messages per window, live data + backlog + CAPTURE UPLOAD
RTC_CHECK_MS = 10 * 60 * 1000      # Compare the timestamps with the RTC every 10 min
AWAKE_LIMIT_S = 6 * 3600           # Stop keeping the device awake after 6 h without sending anything
LOG_EVERY_MS = 60000               # Repeated errors are logged at most once a minute
STATE_SAVE_MS = 5 * 60 * 1000      # While sampling, flush() rewrites state.json at most every 5 min
SLOW_WRITE_MS = 500                # flush() calls slower than this are logged (they block the sampling)

# Set by the CAPTURE commands (and on boot) to wake up the tasks in main.py.
sampling_event = asyncio.Event()
publish_event = asyncio.Event()

_state = None          # Contents of state.json (dict), loaded on first use
_store = None          # CaptureStore of the current capture file
_clock = time.time     # Unix time source; main.py sets it to the RTC (set_clock)
_progress_ticks = None # ticks_ms of the last progress (see keeps_awake())
_progress_age_s = 0    # Seconds that had already passed at _progress_ticks
_gave_up = False
_log_ticks = {}
_last_save_ticks = None  # ticks_ms of the last save_state()


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def _path(name):
    return CAPTURE_DIR + "/" + name


def data_path(capture_id):
    return _path("cap_{}.bin".format(capture_id))


def _file_size(path):
    try:
        return os.stat(path)[6]
    except OSError:
        return -1


def _ensure_dir():
    try:
        os.stat(CAPTURE_DIR)
    except OSError:
        os.mkdir(CAPTURE_DIR)


def _data_files():
    try:
        names = os.listdir(CAPTURE_DIR)
    except OSError:
        return []
    return [n for n in names if n.startswith("cap_") and n.endswith(".bin")]


def free_bytes():
    """Free space in the internal flash, in bytes."""
    st = os.statvfs("/")
    return st[4] * st[0]  # f_bavail * f_bsize


def set_clock(fn):
    """Unix time source (pm.rtc.get_unix_time on the device)."""
    global _clock
    _clock = fn


def log_limited(key, message):
    """Logs an error at most once per LOG_EVERY_MS for each key."""
    now = time.ticks_ms()
    last = _log_ticks.get(key)
    if last is None or time.ticks_diff(now, last) >= LOG_EVERY_MS:
        _log_ticks[key] = now
        utils.log_error(message)


def max_rec_per_msg(rec_size):
    return max(1, SLM_MAX_PAYLOAD_CHARS // (2 * rec_size))


def max_hours(free, rec_size, period_s):
    """Hours of capture that fit in the free space, keeping the reserve."""
    usable = free - RESERVE_BYTES
    if usable <= 0:
        return 0
    return usable / (rec_size / period_s) / 3600


# --------------------------------------------------------------------------
# Data file
# --------------------------------------------------------------------------

class CaptureStore:
    """
    Fixed-size records: appended to the file in blocks (flush()) and kept in
    RAM until then. Record indices count the file first and then RAM.
    """

    def __init__(self, path, rec_size):
        self.path = path
        self.rec_size = rec_size
        self.buf = bytearray()
        self.file_count = 0
        self._tail_dirty = False  # The file ends with a cut record that couldn't be truncated

    def open(self):
        """
        Counts the records in the file and drops a cut record at the end (a
        write interrupted by a reset). Returns the number of bytes dropped.
        """
        size = _file_size(self.path)
        if size < 0:
            size = 0
        partial = size % self.rec_size
        if partial:
            self._truncate(size - partial)
        self.file_count = (size - partial) // self.rec_size
        return partial

    def _truncate(self, good_size):
        try:
            f = open(self.path, "r+b")
            try:
                f.truncate(good_size)
            finally:
                f.close()
        except (AttributeError, OSError):
            # MicroPython files may have no truncate(): the next flush()
            # overwrites the cut record in place instead of appending.
            self._tail_dirty = True

    def count(self):
        return self.file_count + len(self.buf) // self.rec_size

    def pending(self):
        """Records in RAM, not written to the file yet."""
        return len(self.buf) // self.rec_size

    def append(self, record):
        self.buf.extend(record)

    def flush(self, free, reserve):
        """
        Writes the records in RAM to the file, without going below `reserve`
        bytes of free space. Returns (written, dropped, full): dropped records
        didn't fit and are discarded.
        """
        n = self.pending()
        if n == 0:
            return 0, 0, False
        full = False
        if free - n * self.rec_size < reserve:
            full = True
            n = max(0, (free - reserve) // self.rec_size)
        dropped = self.pending() - n
        if n:
            data = bytes(self.buf[:n * self.rec_size])
            if self._tail_dirty:
                f = open(self.path, "r+b")
                try:
                    f.seek(self.file_count * self.rec_size)
                    f.write(data)
                finally:
                    f.close()
                self._tail_dirty = False
            else:
                f = open(self.path, "ab")
                try:
                    f.write(data)
                finally:
                    f.close()
            self.file_count += n
        self.buf = bytearray()
        return n, dropped, full

    def read(self, first, n):
        """Records first..first+n-1 as bytes, from the file and/or RAM."""
        rs = self.rec_size
        out = bytearray()
        if n <= 0:
            return bytes(out)
        if first < self.file_count:
            m = min(n, self.file_count - first)
            f = open(self.path, "rb")
            try:
                f.seek(first * rs)
                out.extend(f.read(m * rs))
            finally:
                f.close()
            first += m
            n -= m
        if n > 0:
            start = (first - self.file_count) * rs
            out.extend(self.buf[start:start + n * rs])
        return bytes(out)

    def ts_at(self, index):
        rec = self.read(index, 1)
        return int.from_bytes(rec[2:6], "big")

    def last_ts(self):
        n = self.count()
        return self.ts_at(n - 1) if n else None

    def find(self, t_from, t_to):
        """
        Binary search: (first, end) indices of the records with
        t_from <= ts <= t_to (end exclusive; first == end if there are none).
        """
        n = self.count()
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.ts_at(mid) < t_from:
                lo = mid + 1
            else:
                hi = mid
        first = lo
        hi = n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.ts_at(mid) <= t_to:
                lo = mid + 1
            else:
                hi = mid
        return first, lo


# --------------------------------------------------------------------------
# Sampling schedule
# --------------------------------------------------------------------------

class SlotTimer:
    """
    Fixed schedule on ticks_ms (next = next + period, no drift build-up) and
    timestamps ts = t0 + k * period, with t0 taken from the RTC. Every
    RTC_CHECK_MS the timestamp is compared with the RTC and t0 is moved if
    they differ by 1 s or more. Slots whose ts is not after the last record
    (RTC behind, or just resumed) must be skipped by the caller.
    """

    def __init__(self, period_s, rtc_now, last_ts, ticks_now):
        self.period = period_s
        self.period_ms = period_s * 1000
        self.t0 = rtc_now
        self.k = 0
        self.last_ts = last_ts if last_ts is not None else -1
        self.next_tick = ticks_now
        self.next_check = time.ticks_add(ticks_now, RTC_CHECK_MS)

    def ts(self):
        return self.t0 + self.k * self.period

    def ms_to_slot(self, ticks_now):
        return time.ticks_diff(self.next_tick, ticks_now)

    def skip_lost(self, ticks_now):
        """Skips the slots that ended already (a read took too long). Returns how many."""
        late = time.ticks_diff(ticks_now, self.next_tick)
        if late < self.period_ms:
            return 0
        lost = late // self.period_ms
        self.k += lost
        self.next_tick = time.ticks_add(self.next_tick, lost * self.period_ms)
        return lost

    def advance(self):
        self.k += 1
        self.next_tick = time.ticks_add(self.next_tick, self.period_ms)

    def rtc_check_due(self, ticks_now):
        return time.ticks_diff(ticks_now, self.next_check) >= 0

    def resync(self, rtc_now, ticks_now):
        """Moves t0 if the RTC differs by >= 1 s. Returns the difference applied (s)."""
        self.next_check = time.ticks_add(ticks_now, RTC_CHECK_MS)
        diff = rtc_now - self.ts()
        if diff >= 1 or diff <= -1:
            self.t0 += diff
            return diff
        return 0

    def accept(self, ts):
        return ts > self.last_ts


# --------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------

def _idle_state():
    return {"state": "idle", "acks": []}


def load_state():
    """Reads state.json (idle if it doesn't exist or can't be read)."""
    global _state, _store, _progress_ticks, _progress_age_s, _gave_up
    _store = None
    try:
        with open(_path(STATE_NAME)) as f:
            st = json.load(f)
        if not isinstance(st, dict) or "state" not in st:
            raise ValueError("no state")
    except Exception as e:
        if _file_size(_path(STATE_NAME)) >= 0:
            utils.log_error("Capture: could not read state.json ({}), taking it as idle.".format(e))
        st = _idle_state()
    if not isinstance(st.get("acks"), list):
        st["acks"] = []
    _state = st
    _gave_up = False
    _progress_ticks = time.ticks_ms()
    _progress_age_s = 0
    last = st.get("last_progress")
    if last is not None:
        try:
            _progress_age_s = max(0, _clock() - last)
        except Exception:
            _progress_age_s = 0
    return _state


def _st():
    if _state is None:
        load_state()
    return _state


def get_state():
    return _st()


def save_state():
    """Atomic write: state.tmp first, then renamed to state.json."""
    global _last_save_ticks
    _last_save_ticks = time.ticks_ms()
    _ensure_dir()
    st = _st()
    if _store is not None:
        st["records"] = _store.file_count
    tmp = _path(STATE_TMP_NAME)
    with open(tmp, "w") as f:
        json.dump(st, f)
    try:
        os.rename(tmp, _path(STATE_NAME))
    except OSError:
        # Filesystems whose rename() doesn't replace an existing file.
        try:
            os.remove(_path(STATE_NAME))
        except OSError:
            pass
        os.rename(tmp, _path(STATE_NAME))


def get_store():
    """CaptureStore of the current capture file, or None if there is no capture."""
    global _store
    st = _st()
    if _store is None and st.get("id") is not None and st.get("rec_size"):
        path = data_path(st["id"])
        if _file_size(path) < 0:
            return None
        store = CaptureStore(path, st["rec_size"])
        dropped = store.open()
        if dropped:
            utils.log_warning("Capture: dropped a cut record ({} bytes) at the end of {}.".format(dropped, path))
        _store = store
        if st.get("next_unsent", 0) > store.count():
            st["next_unsent"] = store.count()
        up = st.get("upload")
        if up is not None and up.get("end", 0) > store.count():
            up["end"] = store.count()
    return _store


def is_active():
    return _st().get("state") == "active"


def total_records():
    s = get_store()
    return s.count() if s else 0


def unsent_records():
    st = _st()
    return max(0, total_records() - st.get("next_unsent", 0))


def has_publish_work():
    st = _st()
    return bool(st.get("acks")) or st.get("upload") is not None or unsent_records() > 0


def _mark_progress():
    global _progress_ticks, _progress_age_s, _gave_up
    _progress_ticks = time.ticks_ms()
    _progress_age_s = 0
    _gave_up = False
    try:
        _st()["last_progress"] = _clock()
    except Exception:
        pass


def keeps_awake():
    """
    True while the device must not deep sleep: capture active, or something
    left to publish (records, CAPTURE UPLOAD, acks), unless nothing could be
    sent for AWAKE_LIMIT_S after the capture ended.
    """
    global _gave_up
    st = _st()
    if st.get("state") == "active":
        return True
    if not has_publish_work():
        return False
    if _gave_up:
        return False
    since = _progress_age_s + time.ticks_diff(time.ticks_ms(), _progress_ticks) // 1000
    if since >= AWAKE_LIMIT_S:
        _gave_up = True
        utils.log_warning("Capture: nothing could be sent for {} h, no longer keeping the device awake. Data stays in flash (CAPTURE UPLOAD).".format(AWAKE_LIMIT_S // 3600))
        return False
    return True


def notify():
    """Wakes up the capture tasks in main.py."""
    sampling_event.set()
    publish_event.set()


def queue_ack(text):
    _st()["acks"].append(text)
    publish_event.set()


MISS_KINDS = ("read", "late", "full")


def add_misses(n, kind):
    """
    Counts n samples that weren't stored, in 'misses' and in 'misses_<kind>':
    read = failed Modbus read or value that can't be encoded (out of range),
    late = slot lost because the device was busy for longer than a period,
    full = record dropped because the flash was full.
    """
    if n:
        st = _st()
        st["misses"] = st.get("misses", 0) + n
        key = "misses_" + kind
        st[key] = st.get(key, 0) + n


def misses_text(st):
    """'misses=<total> misses_read=<n> misses_late=<n> misses_full=<n>' for the acks."""
    parts = ["misses={}".format(st.get("misses", 0))]
    for kind in MISS_KINDS:
        parts.append("misses_{}={}".format(kind, st.get("misses_" + kind, 0)))
    return " ".join(parts)


def note_read_ms(ms):
    st = _st()
    if ms > st.get("max_read_ms", 0):
        st["max_read_ms"] = ms


def _note_write_ms(free_ms, data_ms, state_ms):
    """Keeps the slowest flush() for STATUS and logs the slow ones, split by step."""
    total = free_ms + data_ms + state_ms
    st = _st()
    if total > st.get("max_write_ms", 0):
        st["max_write_ms"] = total
    if total >= SLOW_WRITE_MS:
        utils.log_warning("Capture: flash write took {} ms (free space {} ms, data {} ms, state.json {} ms).".format(total, free_ms, data_ms, state_ms))


def last_ts():
    s = get_store()
    return s.last_ts() if s else None


def channel_configs(modbus_config):
    """Configs of the captured channels, in the order they were captured at START."""
    st = _st()
    by_channel = {}
    for cfg in (modbus_config or {}).get("inputs", []):
        if cfg.get("enable", False) and cfg.get("channel") is not None and cfg.get("channel") not in by_channel:
            by_channel[cfg.get("channel")] = cfg
    return [by_channel[ch] for ch in st.get("channels", []) if ch in by_channel]


def _enabled_channels(modbus_config):
    channels = []
    for cfg in (modbus_config or {}).get("inputs", []):
        if cfg.get("enable", False) and cfg.get("channel") is not None:
            channels.append(cfg.get("channel"))
    return channels


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------

def encode_record(encoder, ts, items, rec_size):
    """
    Binary record for one sample, or None if it can't be stored: a value out
    of the IsurlogLPP range (checked here, so the encoder doesn't log it every
    second) or an encoded payload whose size isn't rec_size.
    """
    types = getattr(encoder, "sensor_types", None)
    if types:
        for ch, lpp_type, value in items:
            info = types.get(lpp_type)
            if info is None:
                continue
            if (type(value) != int and type(value) != float) or not (info["min"] <= value <= info["max"]):
                log_limited("range", "Capture: value {} of channel {} out of the {} range ({} - {}), sample not stored.".format(value, ch, lpp_type, info["min"], info["max"]))
                return None
    data = [[0, "addUnixTime", ts]]
    for item in items:
        data.append(item)
    try:
        record = binascii.unhexlify(encoder.encode(data))
    except Exception as e:
        log_limited("encode", "Capture: could not encode the sample: {}".format(e))
        return None
    if len(record) != rec_size:
        log_limited("size", "Capture: encoded sample is {} bytes instead of {}, not stored.".format(len(record), rec_size))
        return None
    return record


def append(record):
    s = get_store()
    s.append(record)


def pending_records():
    s = get_store()
    return s.pending() if s else 0


def flush(free=None):
    """
    Appends the records in RAM to the file, and saves the state if the last
    save is STATE_SAVE_MS old. If the free space would go below the reserve,
    writes what fits and ends the capture as 'full'.

    The record count comes from the file size on boot, so a reset only loses
    the state changes of the last few minutes: records published again
    (same timestamps, overwritten in InfluxDB) and some misses not counted.
    """
    s = get_store()
    if s is None or s.pending() == 0:
        return 0
    t0 = time.ticks_ms()
    if free is None:
        free = free_bytes()
    t1 = time.ticks_ms()
    written, dropped, full = s.flush(free, RESERVE_BYTES)
    t2 = time.ticks_ms()
    add_misses(dropped, "full")
    st = _st()
    if full and st.get("state") == "active":
        st["state"] = "full"
        _ended()
    elif _last_save_ticks is None or time.ticks_diff(t2, _last_save_ticks) >= STATE_SAVE_MS:
        save_state()
    t3 = time.ticks_ms()
    _note_write_ms(time.ticks_diff(t1, t0), time.ticks_diff(t2, t1), time.ticks_diff(t3, t2))
    return written


def _ended():
    """Common end of a capture (state already set): acks, progress mark and save."""
    st = _st()
    if st["state"] == "full":
        queue_ack("CAPTURE FULL id={} records={}".format(st.get("id"), total_records()))
    queue_ack("CAPTURE END state={} id={} records={} {}".format(st["state"], st.get("id"), total_records(), misses_text(st)))
    _mark_progress()
    save_state()
    notify()
    utils.log_info("Capture {} ended: {}.".format(st.get("id"), st["state"]))


def finish(new_state, reason=None, free=None):
    """
    Ends the active capture: writes the records in RAM, saves the state and
    queues CAPTURE END. Powering the sensors off is up to main.py (the sampling
    task does it as soon as the capture is no longer active).
    """
    st = _st()
    if st.get("state") != "active":
        return False
    if reason:
        utils.log_error("Capture {} ended with {}: {}".format(st.get("id"), new_state, reason))
    s = get_store()
    if s is not None and s.pending():
        try:
            if free is None:
                free = free_bytes()
            written, dropped, full = s.flush(free, RESERVE_BYTES)
            add_misses(dropped, "full")
            if full:
                new_state = "full"
        except Exception as e:
            utils.log_error("Capture: could not write the last records: {}".format(e))
            new_state = "error"
    st["state"] = new_state
    _ended()
    return True


# --------------------------------------------------------------------------
# Publishing
# --------------------------------------------------------------------------

def next_chunk():
    """
    Next block of records to publish: ("data", first, n) for the records not
    published yet, then ("upload", first, n) for a CAPTURE UPLOAD. None if
    there's nothing. A finished upload queues UPLOAD DONE.
    """
    st = _st()
    s = get_store()
    if s is not None:
        per_msg = max_rec_per_msg(s.rec_size)
        first = st.get("next_unsent", 0)
        total = s.count()
        if first < total:
            return ("data", first, min(per_msg, total - first))
    up = st.get("upload")
    if up is not None:
        if s is not None and up["next"] < up["end"]:
            return ("upload", up["next"], min(max_rec_per_msg(s.rec_size), up["end"] - up["next"]))
        st["upload"] = None
        queue_ack("UPLOAD DONE records={}".format(up.get("records", 0)))
    return None


def chunk_hex(first, n):
    return binascii.hexlify(get_store().read(first, n)).decode()


def chunk_published(kind, first, n):
    """A block was published (mqtt_publish returned True)."""
    st = _st()
    if kind == "data":
        if first == st.get("next_unsent", 0):
            st["next_unsent"] = first + n
    else:
        up = st.get("upload")
        if up is not None and first == up["next"]:
            up["next"] = first + n
            if up["next"] >= up["end"]:
                st["upload"] = None
                queue_ack("UPLOAD DONE records={}".format(up.get("records", 0)))
    _mark_progress()


def ack_published(text):
    acks = _st()["acks"]
    if text in acks:
        acks.remove(text)


def pending_acks():
    return list(_st()["acks"])


# --------------------------------------------------------------------------
# Boot
# --------------------------------------------------------------------------

def resume_on_boot(now):
    """
    Called once at boot. An 'active' capture is resumed if now < end (the gap
    stays implicit), or ends as 'done' otherwise. Pending publishing (records,
    CAPTURE UPLOAD, acks) is picked up in both cases.
    Returns "resumed", "ended" (it was active and is now done) or None.
    """
    st = load_state()
    result = None
    if st.get("state") == "active":
        s = get_store()
        if s is None:
            utils.log_error("Capture {}: data file missing, starting it again.".format(st.get("id")))
            _ensure_dir()
            open(data_path(st["id"]), "wb").close()
            s = get_store()
        if now >= st.get("end", 0):
            st["state"] = "done"
            _ended()
            result = "ended"
        else:
            utils.log_warning("Capture {} resumed after a reset ({} records so far, last ts {}).".format(st.get("id"), s.count(), s.last_ts()))
            save_state()
            result = "resumed"
    if st.get("state") == "active" or has_publish_work():
        notify()
    return result


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def _int_args(args):
    try:
        return [int(a) for a in args]
    except ValueError:
        return None


def _start(args, ctx):
    global _state, _store
    st = _st()
    if st.get("state") == "active":
        return "START ERROR capture already active"
    if st.get("state") != "idle" or _data_files():
        return "START ERROR previous capture not deleted"
    channels = _enabled_channels(ctx.get("modbus_config"))
    if not channels:
        return "START ERROR no modbus channels enabled"
    if len(channels) > MAX_CHANNELS:
        return "START ERROR too many modbus channels ({} > {})".format(len(channels), MAX_CHANNELS)
    if ctx.get("modem_type") != "nb-iot":
        return "START ERROR modem is not nb-iot"
    values = _int_args(args)
    if values is None or len(values) > 2:
        return "START ERROR invalid parameters"
    duration = values[0] if len(values) > 0 else DEFAULT_DURATION_S
    period = values[1] if len(values) > 1 else DEFAULT_PERIOD_S
    if duration < 1 or period < 1:
        return "START ERROR invalid parameters"
    rec_size = TS_BYTES + CHANNEL_BYTES * len(channels)
    free = ctx.get("free")
    if free is None:
        free = free_bytes()
    hours = max_hours(free, rec_size, period)
    if hours < 1:
        return "START ERROR not enough free space (max_h={:.1f})".format(hours)

    now = ctx.get("now")
    if now is None:
        now = _clock()
    _ensure_dir()
    open(data_path(now), "wb").close()
    _state = {
        "state": "active", "id": now, "start": now, "end": now + duration, "period": period,
        "channels": channels, "rec_size": rec_size, "next_unsent": 0, "misses": 0,
        "misses_read": 0, "misses_late": 0, "misses_full": 0,
        "max_read_ms": 0, "max_write_ms": 0, "upload": None, "acks": [], "records": 0,
    }
    _store = None
    get_store()
    _mark_progress()
    save_state()
    notify()
    utils.log_info("Capture {} started: channels {}, period {} s, until {}.".format(now, channels, period, now + duration))
    return "START OK id={} ch={} rec={} end={} max_h={}".format(
        now, ",".join([str(c) for c in channels]), rec_size, now + duration, int(hours))


def _stop():
    st = _st()
    if st.get("state") != "active":
        return "STOP ERROR no active capture"
    finish("stopped")
    return "STOP OK id={} records={}".format(st.get("id"), total_records())


def _status(ctx):
    st = _st()
    parts = ["STATUS state={}".format(st.get("state"))]
    if st.get("id") is not None:
        parts.append("id={}".format(st.get("id")))
        parts.append("records={}".format(total_records()))
        parts.append("unsent={}".format(unsent_records()))
        parts.append(misses_text(st))
    try:
        free = ctx.get("free")
        if free is None:
            free = free_bytes()
        parts.append("free_kb={}".format(free // 1024))
    except Exception:
        pass
    if st.get("state") == "active":
        now = ctx.get("now")
        if now is None:
            now = _clock()
        parts.append("left_h={:.1f}".format(max(0, st.get("end", now) - now) / 3600))
    if st.get("id") is not None:
        parts.append("max_read_ms={}".format(st.get("max_read_ms", 0)))
        parts.append("max_write_ms={}".format(st.get("max_write_ms", 0)))
    return " ".join(parts)


def _upload(args):
    st = _st()
    s = get_store()
    if s is None:
        return "UPLOAD ERROR no capture file"
    n = s.count()
    if len(args) == 0:
        t_from = s.ts_at(0) if n else st.get("start", 0)
        t_to = s.ts_at(n - 1) if n else st.get("start", 0)
    else:
        t_from = args[0]
        t_to = args[1] if len(args) > 1 else (s.ts_at(n - 1) if n else t_from)
    first, end = s.find(t_from, t_to)
    if st.get("upload") is not None:
        utils.log_warning("Capture: new CAPTURE UPLOAD replaces the pending one.")
    st["upload"] = {"from": t_from, "to": t_to, "next": first, "end": end, "records": end - first}
    _mark_progress()
    save_state()
    notify()
    return "UPLOAD OK from={} to={} records={}".format(t_from, t_to, end - first)


def _delete():
    global _state, _store
    st = _st()
    if st.get("state") == "active":
        return "DELETE ERROR capture active"
    if st.get("upload") is not None:
        return "DELETE ERROR upload in progress"
    try:
        for name in _data_files():
            os.remove(_path(name))
        _store = None
        _state = _idle_state()
        _state["acks"] = st.get("acks", [])  # Acks not published yet are still sent
        save_state()
    except Exception as e:
        return "DELETE ERROR {}".format(e)
    utils.log_info("Capture data deleted.")
    return "DELETE OK"


def handle_command(text, ctx):
    """
    Runs a 'CAPTURE ...' command and returns the text of its ack.
    ctx: dict with 'now' (unix), 'modbus_config', 'modem_type' and,
    optionally, 'free' (bytes; os.statvfs is used otherwise).
    """
    parts = text.split()
    if len(parts) < 2 or parts[0] != "CAPTURE":
        return "ERROR unknown command"
    cmd, args = parts[1], parts[2:]
    try:
        if cmd == "START":
            return _start(args, ctx)
        if cmd == "STOP" and not args:
            return _stop()
        if cmd == "STATUS" and not args:
            return _status(ctx)
        if cmd == "UPLOAD":
            values = _int_args(args)
            if values is None or len(values) > 2:
                return "ERROR unknown command"
            return _upload(values)
        if cmd == "DELETE" and not args:
            return _delete()
    except Exception as e:
        utils.log_error("Capture command '{}' failed: {}".format(text, e))
        return "{} ERROR {}".format(cmd, e)
    return "ERROR unknown command"
