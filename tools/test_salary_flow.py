from django.test import Client
from django.utils import timezone

c = Client()
try:
    resp = c.get('/salaries/create/')
    print('GET /salaries/create/ ->', resp.status_code)

    from apps.employees.models import Employee
    emp = Employee.objects.filter(is_active=True).first()
    print('Found employee:', emp and emp.pk)

    if not emp:
        print('No active employee found; aborting.')
    else:
        post = {'search': '1', 'employee': str(emp.pk), 'month': '5', 'year': '2026'}
        resp2 = c.post('/salaries/create/', post, follow=True)
        print('POST search ->', resp2.status_code)
        ctx = getattr(resp2, 'context', None)
        if ctx is None:
            print('No context returned from POST.')
        else:
            print('attendance_summary in context:', 'attendance_summary' in ctx)
            print('attendance_summary:', ctx.get('attendance_summary'))

        # Fetch attendance print report
        url = f'/attendance/print_report/?employee={emp.pk}&month=5&year=2026'
        resp3 = c.get(url)
        print('GET', url, '->', resp3.status_code)
        ctx3 = getattr(resp3, 'context', None)
        print('summary_data present in report context:', ctx3 and 'summary_data' in ctx3)
        print('summary_data:', ctx3.get('summary_data') if ctx3 else None)

except Exception as e:
    print('Error during test:', e)
