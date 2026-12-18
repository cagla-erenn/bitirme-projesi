"""Ana ekran (dashboard) için canlı analitik hesapları.

Bütün değerler istek anında veritabanından hesaplanır; sabit/örnek sayı yoktur.
Kullanıcı yalnızca erişim yetkisi olan taleplerin verisini görür (``items`` zaten
``visible_requests`` ile süzülmüş olarak gelir).
"""
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from django.utils import timezone

from workflow.models import ActivityLog, Defect, TestExecution, WorkRequest

TREND_DAYS = 14
AGE_BUCKETS = (('0-2', 0, 2), ('3-7', 3, 7), ('8-14', 8, 14), ('15+', 15, None))


def _day(value):
    return timezone.localtime(value).date()


def trend(ids, days=TREND_DAYS):
    """Son ``days`` günün günlük talep, işlem ve test sonucu sayıları."""
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    since = timezone.make_aware(datetime.combine(start, time.min))
    created = Counter(_day(x) for x in WorkRequest.objects.filter(pk__in=ids, created_at__gte=since).values_list('created_at', flat=True))
    activity = Counter(_day(x) for x in ActivityLog.objects.filter(work_request__in=ids, created_at__gte=since).values_list('created_at', flat=True))
    passed, failed = Counter(), Counter()
    runs = TestExecution.objects.filter(test_case__requirement__work_request__in=ids, executed_at__gte=since).values_list('executed_at', 'result')
    for when, result in runs:
        if result == TestExecution.Result.PASSED:
            passed[_day(when)] += 1
        elif result == TestExecution.Result.FAILED:
            failed[_day(when)] += 1
    rows = []
    for i in range(days):
        d = start + timedelta(days=i)
        rows.append({'date': d.isoformat(), 'created': created[d], 'activity': activity[d], 'passed': passed[d], 'failed': failed[d]})
    return rows


def aging(items):
    """Tamamlanmamış taleplerin oluşturulmadan bu yana geçen gün dağılımı."""
    today = timezone.localdate()
    counts = {name: 0 for name, _, _ in AGE_BUCKETS}
    oldest = None
    rows = items.exclude(status=WorkRequest.Status.COMPLETED).values_list('id', 'title', 'created_at', 'status')
    for pk, title, created_at, status in rows:
        age = (today - _day(created_at)).days
        for name, low, high in AGE_BUCKETS:
            if age >= low and (high is None or age <= high):
                counts[name] += 1
                break
        if oldest is None or age > oldest['age_days']:
            oldest = {'id': pk, 'title': title, 'status': status, 'age_days': age}
    return {'buckets': [{'label': name, 'count': counts[name]} for name, _, _ in AGE_BUCKETS], 'oldest': oldest}


def workload(items, defects):
    """Kişi başına açık iş: aşama sahipliği + açık hata ataması."""
    load = defaultdict(lambda: {'analysis': 0, 'development': 0, 'testing': 0, 'defects': 0})
    people = {}
    open_items = items.exclude(status=WorkRequest.Status.COMPLETED).select_related('analyst', 'assigned_to', 'assigned_tester')
    for item in open_items:
        owner, key = {
            WorkRequest.Status.ANALYSIS: (item.analyst, 'analysis'),
            WorkRequest.Status.DEVELOPMENT: (item.assigned_to, 'development'),
            WorkRequest.Status.TESTING: (item.assigned_tester or item.analyst, 'testing'),
        }.get(item.status, (None, None))
        if owner:
            people[owner.pk] = owner
            load[owner.pk][key] += 1
    for defect in defects.exclude(status=Defect.Status.CLOSED).exclude(assigned_to=None).select_related('assigned_to'):
        people[defect.assigned_to_id] = defect.assigned_to
        load[defect.assigned_to_id]['defects'] += 1
    rows = []
    for pk, counts in load.items():
        user = people[pk]
        name = user.get_full_name() or user.username
        rows.append({'id': pk, 'name': name, **counts, 'total': sum(counts.values())})
    return sorted(rows, key=lambda r: (-r['total'], r['name']))[:8]


def summary(items, ids, defects):
    priority = Counter(items.values_list('priority', flat=True))
    severity = Counter(defects.exclude(status=Defect.Status.CLOSED).values_list('severity', flat=True))
    week_ago = timezone.now() - timedelta(days=7)
    two_weeks_ago = week_ago - timedelta(days=7)
    this_week = ActivityLog.objects.filter(work_request__in=ids, created_at__gte=week_ago).count()
    last_week = ActivityLog.objects.filter(work_request__in=ids, created_at__gte=two_weeks_ago, created_at__lt=week_ago).count()
    return {
        'trend': trend(ids),
        'aging': aging(items),
        'workload': workload(items, defects),
        'priority_counts': {key: priority.get(key, 0) for key in WorkRequest.Priority.values},
        'severity_counts': {key: severity.get(key, 0) for key in Defect.Severity.values},
        'activity_week': {'current': this_week, 'previous': last_week},
    }
