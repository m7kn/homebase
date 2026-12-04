"""Compute resource collector (CPU, memory, swap, GPU, and sensors)."""

import os
from pathlib import Path
import platform
import re
import time

from homebase.config import ComputeConfig
from homebase.core.runner import check_tool, run_command, run_json
from homebase.models import (
    ComputeInfo,
    CpuInfo,
    GpuInfo,
    MemoryInfo,
    ProcessInfo,
    SensorReading,
)

_PREV_CPU_TIMES: tuple[int, int] | None = None
_STATIC_GPU_PCI: list[dict[str, str]] | None = None
_POWER_PROFILE_LINE = re.compile(r"^\s*\*?\s*([a-zA-Z0-9_-]+)\s*:")
_PROC_CPU_STATE: dict[str, object] | None = None
_CLOCK_TICKS = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
_PAGE_SIZE = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096



def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _read_int(path: Path) -> int | None:
    text = _read_text(path)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def _read_proc_stat_times() -> tuple[int, int] | None:
    text = _read_text(Path("/proc/stat"))
    if not text:
        return None
    first_line = text.splitlines()[0]
    parts = first_line.split()
    if len(parts) < 5 or parts[0] != "cpu":
        return None
    try:
        values = [int(x) for x in parts[1:]]
    except ValueError:
        return None
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    total = sum(values)
    return idle, total


def _sample_cpu_usage() -> float:
    global _PREV_CPU_TIMES
    current = _read_proc_stat_times()
    if current is None:
        return 0.0

    if _PREV_CPU_TIMES is None:
        time.sleep(0.05)
        second = _read_proc_stat_times()
        if second is None:
            _PREV_CPU_TIMES = current
            return 0.0
        prev_idle, prev_total = current
        cur_idle, cur_total = second
        _PREV_CPU_TIMES = second
    else:
        prev_idle, prev_total = _PREV_CPU_TIMES
        cur_idle, cur_total = current
        _PREV_CPU_TIMES = current

    delta_total = cur_total - prev_total
    delta_idle = cur_idle - prev_idle
    if delta_total <= 0:
        return 0.0
    usage = ((delta_total - delta_idle) / delta_total) * 100.0
    return round(max(0.0, min(100.0, usage)), 1)


def get_power_profile() -> tuple[str | None, tuple[str, ...]]:
    """Return the active power-profiles-daemon profile and available profiles."""
    if not check_tool("powerprofilesctl"):
        return None, ()

    active: str | None = None
    active_res = run_command(["powerprofilesctl", "get"])
    if active_res.ok and active_res.stdout.strip():
        active = active_res.stdout.strip().splitlines()[0].strip() or None

    profiles: list[str] = []
    list_res = run_command(["powerprofilesctl", "list"])
    if list_res.ok:
        for line in list_res.stdout.splitlines():
            match = _POWER_PROFILE_LINE.match(line)
            if not match:
                continue
            name = match.group(1).strip()
            if name and name not in profiles:
                profiles.append(name)
    return active, tuple(profiles)


def set_power_profile(profile: str) -> tuple[bool, str]:
    """Switch the active power profile via powerprofilesctl."""
    name = profile.strip()
    if not name:
        return False, "No power profile specified"
    if not check_tool("powerprofilesctl"):
        return False, "Missing system tool: powerprofilesctl"
    res = run_command(["powerprofilesctl", "set", name])
    if res.ok:
        return True, name
    return False, res.error or f"Failed to set power profile {name}"


def get_cpu_info() -> CpuInfo:
    """Collect CPU model, core counts, frequencies, governor, usage%, and load average."""
    model = ""
    fallback_mhz: list[float] = []
    physical_pairs: set[tuple[str, str]] = set()
    cur_phys_id = "0"
    cur_core_id: str | None = None

    cpuinfo_text = _read_text(Path("/proc/cpuinfo"))
    if cpuinfo_text:
        for line in cpuinfo_text.splitlines():
            if not line.strip():
                if cur_core_id is not None:
                    physical_pairs.add((cur_phys_id, cur_core_id))
                cur_phys_id = "0"
                cur_core_id = None
                continue
            if ":" not in line:
                continue
            key, val = (part.strip() for part in line.split(":", 1))
            if key in ("model name", "Model", "Processor") and not model:
                model = val
            elif key == "physical id":
                cur_phys_id = val
            elif key == "core id":
                cur_core_id = val
            elif key == "cpu MHz":
                try:
                    fallback_mhz.append(float(val))
                except ValueError:
                    pass
        if cur_core_id is not None:
            physical_pairs.add((cur_phys_id, cur_core_id))

    if not model:
        model = platform.processor() or "Unknown CPU"

    logical_cores = os.cpu_count() or 1
    physical_cores = len(physical_pairs) if physical_pairs else logical_cores

    cpufreq_base = Path("/sys/devices/system/cpu")
    governor = _read_text(cpufreq_base / "cpu0" / "cpufreq" / "scaling_governor")

    cur_freqs: list[float] = []
    for freq_file in sorted(cpufreq_base.glob("cpu[0-9]*/cpufreq/scaling_cur_freq")):
        khz = _read_int(freq_file)
        if khz is not None and khz > 0:
            cur_freqs.append(khz / 1000.0)

    current_mhz: float | None = None
    if cur_freqs:
        current_mhz = round(sum(cur_freqs) / len(cur_freqs), 1)
    elif fallback_mhz:
        current_mhz = round(sum(fallback_mhz) / len(fallback_mhz), 1)

    min_khz = _read_int(cpufreq_base / "cpu0" / "cpufreq" / "cpuinfo_min_freq")
    max_khz = _read_int(cpufreq_base / "cpu0" / "cpufreq" / "cpuinfo_max_freq")
    min_mhz = round(min_khz / 1000.0, 1) if min_khz else None
    max_mhz = round(max_khz / 1000.0, 1) if max_khz else None

    load_avg = (0.0, 0.0, 0.0)
    load_text = _read_text(Path("/proc/loadavg"))
    if load_text:
        parts = load_text.split()
        if len(parts) >= 3:
            try:
                load_avg = (float(parts[0]), float(parts[1]), float(parts[2]))
            except ValueError:
                pass
    else:
        try:
            l1, l5, l15 = os.getloadavg()
            load_avg = (round(l1, 2), round(l5, 2), round(l15, 2))
        except OSError:
            pass

    power_profile, available_profiles = get_power_profile()
    return CpuInfo(
        model=model,
        physical_cores=physical_cores,
        logical_cores=logical_cores,
        current_mhz=current_mhz,
        min_mhz=min_mhz,
        max_mhz=max_mhz,
        governor=governor,
        usage_percent=_sample_cpu_usage(),
        load_avg=load_avg,
        power_profile=power_profile,
        available_profiles=available_profiles,
    )


def get_memory_info() -> MemoryInfo:
    """Collect RAM and swap totals and usage from /proc/meminfo."""
    values_kb: dict[str, int] = {}
    mem_text = _read_text(Path("/proc/meminfo"))
    if mem_text:
        for line in mem_text.splitlines():
            if ":" not in line:
                continue
            key, rest = line.split(":", 1)
            parts = rest.strip().split()
            if parts:
                try:
                    values_kb[key] = int(parts[0])
                except ValueError:
                    pass

    total = values_kb.get("MemTotal", 0) * 1024
    available = values_kb.get("MemAvailable", values_kb.get("MemFree", 0)) * 1024
    cached = values_kb.get("Cached", 0) * 1024
    used = max(0, total - available)

    swap_total = values_kb.get("SwapTotal", 0) * 1024
    swap_free = values_kb.get("SwapFree", 0) * 1024
    swap_used = max(0, swap_total - swap_free)

    return MemoryInfo(
        total_bytes=total,
        available_bytes=available,
        used_bytes=used,
        cached_bytes=cached,
        swap_total_bytes=swap_total,
        swap_used_bytes=swap_used,
    )


def _get_pci_gpu_entries(*, force_refresh: bool = False) -> list[dict[str, str]]:
    global _STATIC_GPU_PCI
    if _STATIC_GPU_PCI is not None and not force_refresh:
        return _STATIC_GPU_PCI

    res = run_command(["lspci", "-vmm"])
    if not res.ok:
        _STATIC_GPU_PCI = []
        return _STATIC_GPU_PCI

    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            if current:
                dev_class = current.get("Class", "")
                if any(tag in dev_class for tag in ("VGA", "3D", "Display")):
                    entries.append(current)
                current = {}
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            current[key.strip()] = val.strip()
    if current:
        dev_class = current.get("Class", "")
        if any(tag in dev_class for tag in ("VGA", "3D", "Display")):
            entries.append(current)

    _STATIC_GPU_PCI = entries
    return entries


def _pci_driver_for_slot(slot: str) -> str | None:
    full_slot = slot if slot.count(":") == 2 else f"0000:{slot}"
    driver_link = Path("/sys/bus/pci/devices") / full_slot / "driver"
    try:
        if driver_link.is_symlink():
            return driver_link.resolve().name
    except OSError:
        pass
    return None


def _read_amd_drm_metrics(slot: str) -> tuple[int | None, int | None, float | None]:
    full_slot = slot if slot.count(":") == 2 else f"0000:{slot}"
    for card_dir in sorted(Path("/sys/class/drm").glob("card[0-9]*")):
        device_dir = card_dir / "device"
        try:
            if device_dir.resolve().name != full_slot:
                continue
        except OSError:
            continue
        used = _read_int(device_dir / "mem_info_vram_used")
        total = _read_int(device_dir / "mem_info_vram_total")
        temp_c: float | None = None
        for temp_file in sorted((device_dir / "hwmon").glob("hwmon*/temp1_input")):
            milli = _read_int(temp_file)
            if milli is not None:
                temp_c = round(milli / 1000.0, 1)
                break
        return used, total, temp_c
    return None, None, None


def _parse_float_or_none(val: str) -> float | None:
    cleaned = val.strip()
    if not cleaned or cleaned.lower() in ("[n/a]", "n/a", "[not supported]"):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _query_nvidia_smi() -> list[GpuInfo]:
    if not check_tool("nvidia-smi"):
        return []
    res = run_command([
        "nvidia-smi",
        "--query-gpu=name,memory.used,memory.total,temperature.gpu,utilization.gpu",
        "--format=csv,noheader,nounits",
    ])
    if not res.ok or not res.stdout.strip():
        return []

    gpus: list[GpuInfo] = []
    for line in res.stdout.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        used_mib = _parse_float_or_none(parts[1])
        total_mib = _parse_float_or_none(parts[2])
        temp = _parse_float_or_none(parts[3])
        util = _parse_float_or_none(parts[4])
        gpus.append(
            GpuInfo(
                name=parts[0],
                driver="nvidia",
                vram_used_bytes=int(used_mib * 1024 * 1024) if used_mib is not None else None,
                vram_total_bytes=int(total_mib * 1024 * 1024) if total_mib is not None else None,
                temp_celsius=temp,
                utilization_percent=util,
            )
        )
    return gpus


def get_gpu_info(*, force_static: bool = False) -> tuple[GpuInfo, ...]:
    """Collect GPU information via lspci, nvidia-smi, and sysfs DRM."""
    pci_gpus = _get_pci_gpu_entries(force_refresh=force_static)
    nvidia_gpus = _query_nvidia_smi()

    if not pci_gpus:
        return tuple(nvidia_gpus)

    results: list[GpuInfo] = []
    nv_idx = 0
    for entry in pci_gpus:
        slot = entry.get("Slot", "")
        vendor = entry.get("Vendor", "")
        device = entry.get("Device", "Unknown GPU")
        driver = _pci_driver_for_slot(slot)

        if "nvidia" in vendor.lower() and nv_idx < len(nvidia_gpus):
            results.append(nvidia_gpus[nv_idx])
            nv_idx += 1
            continue

        vram_used, vram_total, temp_c = _read_amd_drm_metrics(slot)
        short_vendor = vendor.split()[0] if vendor else ""
        full_name = f"{short_vendor} {device}".strip() if short_vendor and short_vendor not in device else device
        results.append(
            GpuInfo(
                name=full_name,
                driver=driver,
                vram_used_bytes=vram_used,
                vram_total_bytes=vram_total,
                temp_celsius=temp_c,
                utilization_percent=None,
            )
        )

    while nv_idx < len(nvidia_gpus):
        results.append(nvidia_gpus[nv_idx])
        nv_idx += 1

    return tuple(results)


def get_sensors() -> tuple[SensorReading, ...]:
    """Collect temperature and fan readings from sysfs hwmon, with sensors -j fallback."""
    readings: list[SensorReading] = []
    hwmon_root = Path("/sys/class/hwmon")
    if hwmon_root.is_dir():
        for hwmon_dir in sorted(hwmon_root.glob("hwmon*")):
            chip = _read_text(hwmon_dir / "name") or hwmon_dir.name
            for temp_input in sorted(hwmon_dir.glob("temp*_input")):
                milli = _read_int(temp_input)
                if milli is None:
                    continue
                celsius = round(milli / 1000.0, 1)
                if celsius < -50.0 or celsius > 200.0:
                    continue
                prefix = temp_input.name[:-6]  # strip "_input"
                label = _read_text(hwmon_dir / f"{prefix}_label") or prefix
                readings.append(
                    SensorReading(chip=chip, label=label, value=celsius, unit="°C")
                )

            for fan_input in sorted(hwmon_dir.glob("fan*_input")):
                rpm = _read_int(fan_input)
                if rpm is None:
                    continue
                prefix = fan_input.name[:-6]
                label = _read_text(hwmon_dir / f"{prefix}_label") or prefix
                readings.append(
                    SensorReading(chip=chip, label=label, value=float(rpm), unit="RPM")
                )

    if readings:
        return tuple(readings)

    # Optional fallback to lm-sensors JSON output
    data, res = run_json(["sensors", "-j"])
    if res.ok and isinstance(data, dict):
        for chip, chip_data in data.items():
            if not isinstance(chip_data, dict):
                continue
            for feature, vals in chip_data.items():
                if not isinstance(vals, dict):
                    continue
                for key, val in vals.items():
                    if not isinstance(val, (int, float)):
                        continue
                    if key.endswith("_input") and "temp" in key:
                        readings.append(
                            SensorReading(chip=chip, label=feature, value=round(float(val), 1), unit="°C")
                        )
                    elif key.endswith("_input") and "fan" in key:
                        readings.append(
                            SensorReading(chip=chip, label=feature, value=float(val), unit="RPM")
                        )

    return tuple(readings)


def _read_process_stat(pid: int) -> tuple[str, int, int] | None:
    """Return ``(name, cpu_ticks, rss_pages)`` from /proc/<pid>/stat."""
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    left = text.find("(")
    right = text.rfind(")")
    if left < 0 or right <= left:
        return None
    name = text[left + 1 : right]
    fields = text[right + 2 :].split()
    if len(fields) < 22:
        return None
    try:
        utime = int(fields[11])
        stime = int(fields[12])
        rss_pages = int(fields[21])
    except (IndexError, ValueError):
        return None
    return name, utime + stime, max(0, rss_pages)


def _read_process_rss_bytes(pid: int, fallback_pages: int) -> int:
    try:
        text = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return fallback_pages * _PAGE_SIZE
    for line in text.splitlines():
        if not line.startswith("VmRSS:"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            try:
                return int(parts[1]) * 1024
            except ValueError:
                break
    return fallback_pages * _PAGE_SIZE


def _snapshot_processes() -> dict[int, tuple[str, int, int]]:
    snapshot: dict[int, tuple[str, int, int]] = {}
    try:
        entries = os.scandir("/proc")
    except OSError:
        return snapshot
    with entries:
        for entry in entries:
            if not entry.name.isdigit():
                continue
            stat = _read_process_stat(int(entry.name))
            if stat is not None:
                snapshot[int(entry.name)] = stat
    return snapshot


def get_top_processes(
    count: int = 5,
) -> tuple[tuple[ProcessInfo, ...], tuple[ProcessInfo, ...]]:
    """Return ``(top_cpu, top_memory)`` process snapshots from /proc."""
    global _PROC_CPU_STATE

    limit = max(1, min(50, int(count)))
    first = _snapshot_processes()
    first_times = _read_proc_stat_times()
    first_total = first_times[1] if first_times is not None else 0
    if _PROC_CPU_STATE is None:
        time.sleep(0.05)
        current = _snapshot_processes()
        previous = first
        previous_total = first_total
    else:
        current = first
        previous = _PROC_CPU_STATE.get("procs", {})
        if not isinstance(previous, dict):
            previous = {}
        previous_total_obj = _PROC_CPU_STATE.get("total", 0)
        previous_total = int(previous_total_obj) if isinstance(previous_total_obj, int) else 0

    stat_times = _read_proc_stat_times()
    current_total = stat_times[1] if stat_times is not None else 0
    delta_total = max(1, current_total - previous_total)
    logical_cores = os.cpu_count() or 1

    _PROC_CPU_STATE = {"procs": current, "total": current_total}

    cpu_values: list[tuple[int, str, float, int]] = []
    for pid, (name, ticks, rss_pages) in current.items():
        prev_ticks = previous.get(pid, (name, ticks, rss_pages))[1]
        delta_ticks = max(0, ticks - prev_ticks)
        cpu_percent = (delta_ticks / delta_total) * logical_cores * 100.0
        cpu_values.append((pid, name, round(cpu_percent, 1), rss_pages))

    top_cpu_candidates = sorted(cpu_values, key=lambda item: item[2], reverse=True)[:limit]
    top_mem_candidates = sorted(cpu_values, key=lambda item: item[3], reverse=True)[:limit]
    candidates = {item[0]: item for item in (*top_cpu_candidates, *top_mem_candidates)}

    rss_bytes = {
        pid: _read_process_rss_bytes(pid, item[3])
        for pid, item in candidates.items()
    }

    top_cpu = tuple(
        ProcessInfo(
            pid=pid,
            name=name,
            cpu_percent=cpu_percent,
            rss_bytes=rss_bytes.get(pid, rss_pages * _PAGE_SIZE),
        )
        for pid, name, cpu_percent, rss_pages in top_cpu_candidates
    )
    top_memory = tuple(
        ProcessInfo(
            pid=pid,
            name=name,
            cpu_percent=cpu_percent,
            rss_bytes=rss_bytes.get(pid, rss_pages * _PAGE_SIZE),
        )
        for pid, name, cpu_percent, rss_pages in sorted(
            top_mem_candidates, key=lambda item: rss_bytes.get(item[0], 0), reverse=True
        )
    )
    return top_cpu, top_memory


def get_compute_data(
    *,
    force_static: bool = False,
    config: ComputeConfig | None = None,
) -> ComputeInfo:
    """Collect a full compute snapshot combining dynamic metrics and cached bus data.

    ``config`` is accepted so callers can share one typed configuration object;
    raw metrics are always returned in canonical units (bytes and Celsius).
    Display conversion and threshold colouring happen in the UI layer.
    """
    filters = config if config is not None else ComputeConfig()
    top_cpu: tuple[ProcessInfo, ...] = ()
    top_memory: tuple[ProcessInfo, ...] = ()
    if filters.show_top_processes:
        top_cpu, top_memory = get_top_processes(filters.top_processes_count)
    return ComputeInfo(
        cpu=get_cpu_info(),
        memory=get_memory_info(),
        gpus=get_gpu_info(force_static=force_static),
        sensors=get_sensors(),
        top_cpu_processes=top_cpu,
        top_memory_processes=top_memory,
    )
