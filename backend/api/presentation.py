from workflow import services
from workflow.permissions import role, can_edit_request
from workflow.models import Defect


def user_data(user):
    if user is None:
        return None
    return {'id': user.pk, 'username': user.username, 'name': user.get_full_name() or user.username,
            'role': role(user), 'is_active': user.is_active,
            'first_name': user.first_name, 'last_name': user.last_name}


def requirement_data(req):
    return {'id': req.pk, 'work_request_id': req.work_request_id, 'title': req.title,
            'description': req.description, 'acceptance_criteria': req.acceptance_criteria,
            'version': req.version, 'updated_at': req.updated_at.isoformat()}


def execution_data(run, *, snapshot=True):
    data = {'id': run.pk, 'test_case_id': run.test_case_id, 'result': run.result,
            'actual_result': run.actual_result, 'environment': run.environment,
            'case_version': run.case_version, 'requirement_version': run.requirement_version,
            'executed_by': user_data(run.executed_by), 'executed_at': run.executed_at.isoformat(),
            'retested_defect_id': run.retested_defect_id, 'fix_attempt': run.fix_attempt}
    if snapshot:
        data['snapshot'] = run.snapshot
    return data


def defect_data(defect):
    return {'id': defect.pk, 'execution_id': defect.execution_id,
            'test_case_id': defect.execution.test_case_id,
            'work_request_id': defect.execution.test_case.requirement.work_request_id,
            'title': defect.title, 'description': defect.description, 'severity': defect.severity,
            'assigned_to': user_data(defect.assigned_to), 'status': defect.status,
            'fix_notes': defect.fix_notes, 'fix_attempt': defect.fix_attempt,
            'fix_submitted_at': defect.fix_submitted_at.isoformat() if defect.fix_submitted_at else None,
            'closed_by_run_id': defect.closed_by_run_id, 'created_by': user_data(defect.created_by),
            'created_at': defect.created_at.isoformat()}


def case_data(case, *, include_history=False):
    latest = case.executions.select_related('executed_by').first()
    current = bool(latest and latest.case_version == case.version and latest.requirement_version == case.requirement.version)
    state = latest.result if current else ('stale' if latest else 'pending')
    data = {'id': case.pk, 'requirement_id': case.requirement_id,
            'work_request_id': case.requirement.work_request_id,
            'requirement_title': case.requirement.title, 'requirement_version': case.requirement.version,
            'title': case.title, 'preconditions': case.preconditions, 'steps': case.steps,
            'expected_result': case.expected_result, 'version': case.version,
            'state': state, 'latest_execution': execution_data(latest, snapshot=False) if latest else None}
    if include_history:
        data['executions'] = [execution_data(x) for x in case.executions.select_related('executed_by')[:100]]
        data['execution_count'] = case.executions.count()
    return data


def request_data(item, user, *, detail=False):
    data = {'id': item.pk, 'title': item.title, 'description': item.description,
            'priority': item.priority, 'status': item.status, 'revision': item.revision,
            'created_by': user_data(item.created_by), 'assigned_to': user_data(item.assigned_to),
            'created_at': item.created_at.isoformat(), 'updated_at': item.updated_at.isoformat(),
            'analyst': user_data(item.analyst), 'assigned_tester': user_data(item.assigned_tester),
            'owner_id': item.owner_id,
            'development_started_at': item.development_started_at.isoformat() if item.development_started_at else None}
    if detail:
        for name in ('objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks'):
            data[name] = getattr(item, name)
        requirements = list(item.requirements.prefetch_related('test_cases'))
        data['requirements'] = [dict(requirement_data(req), cases=[case_data(c) for c in req.test_cases.all()]) for req in requirements]
        data['defects'] = [defect_data(x) for x in Defect.objects.filter(
            execution__test_case__requirement__work_request=item).select_related(
                'assigned_to', 'created_by', 'execution__test_case__requirement')]
        data['completion_issues'] = services.completion_issues(item)
        owns = item.owner_id == user.pk
        data['can_manage_definition'] = owns and role(user) in ('manager', 'analyst')
        data['can_record_test'] = owns and role(user) in ('manager', 'analyst') and item.status == 'testing'
        data['can_start_work'] = owns and role(user) == 'developer' and item.status == 'development' and not item.development_started_at
        data['available_transitions'] = services.TRANSITIONS.get(item.status, []) if role(user) in ('manager', 'analyst') and (owns or item.status == 'new') else (
            ['testing'] if role(user) == 'developer' and item.assigned_to_id == user.pk and item.status == 'development' else [])
        data['can_edit'] = can_edit_request(user, item)
        data['transition_issues'] = {target: services.transition_issues(item, target) for target in data['available_transitions']}
    return data
