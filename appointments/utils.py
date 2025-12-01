# appointments/utils.py
from datetime import datetime, timedelta, time
from django.utils import timezone
from .models import VetSchedule, VetTimeOff, Appointment
from django.db.models import Q

def daterange(start_dt, end_dt, delta):
    cur = start_dt
    while cur + delta <= end_dt:
        yield cur
        cur = cur + delta

def get_vet_daily_slots(vet, target_date, service_duration_minutes, slot_padding_minutes=0):
    """
    Returns list of available (start_datetime, end_datetime) for the vet on target_date.
    - slot_padding_minutes: optional gap between appointments.
    """
    # 1) find schedules for that weekday
    weekday = target_date.weekday()  # Monday=0
    schedules = VetSchedule.objects.filter(vet=vet, week_day=weekday)

    # 2) gather existing appointments and timeoffs for that date
    day_start = datetime.combine(target_date, time.min).replace(tzinfo=timezone.get_current_timezone())
    day_end = datetime.combine(target_date, time.max).replace(tzinfo=timezone.get_current_timezone())

    appointments = Appointment.objects.filter(
        vet=vet,
        status__in=["pending","confirmed"],
        start__lt=day_end,
        end__gt=day_start
    )

    timeoffs = VetTimeOff.objects.filter(
        vet=vet,
        start_datetime__lt=day_end,
        end_datetime__gt=day_start
    )

    busy_intervals = []
    for ap in appointments:
        busy_intervals.append((ap.start, ap.end))
    for t in timeoffs:
        busy_intervals.append((t.start_datetime, t.end_datetime))

    # normalize busy intervals (merge overlaps)
    busy_intervals.sort(key=lambda x: x[0])
    merged = []
    for s,e in busy_intervals:
        if not merged:
            merged.append([s,e])
        else:
            if s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s,e])

    # 3) iterate schedules and produce candidate slots
    available_slots = []
    slot_delta = timedelta(minutes=service_duration_minutes + slot_padding_minutes)

    for sched in schedules:
        sched_start = datetime.combine(target_date, sched.start_time).replace(tzinfo=timezone.get_current_timezone())
        sched_end = datetime.combine(target_date, sched.end_time).replace(tzinfo=timezone.get_current_timezone())
        # iterate potential starts
        candidate = sched_start
        while candidate + timedelta(minutes=service_duration_minutes) <= sched_end:
            cand_end = candidate + timedelta(minutes=service_duration_minutes)
            # check overlap with merged busy intervals
            conflict = False
            for bstart, bend in merged:
                if candidate < bend and cand_end > bstart:
                    conflict = True
                    break
            if not conflict and candidate >= timezone.now():
                available_slots.append((candidate, cand_end))
            candidate = candidate + timedelta(minutes=15)  # step granularity, 15 min recommended

    # return sorted unique slots
    return available_slots
