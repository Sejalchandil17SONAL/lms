from app import app, db
from customer.models import Customer
import time

with app.app_context():
    db.create_all()
    ts = str(int(time.time()))
    emails = [f'demo_user_{ts}_{i}@example.com' for i in range(3)]

    # Remove any existing demo users
    for e in emails:
        ex = Customer.query.filter_by(email=e).first()
        if ex:
            db.session.delete(ex)
    db.session.commit()

    client = app.test_client()

    for i, email in enumerate(emails):
        data = {
            'full-name': f'Demo User {i}',
            'email': email,
            'password': 'demo',
            'gender': 'Other',
            'mobile': f'90000000{10 + i}'
        }
        resp = client.post('/sign_up', data=data, follow_redirects=True)
        print('Posted', email, '-> status', resp.status_code)

    print('\nChecking DB entries:')
    rows = Customer.query.order_by(Customer.id.desc()).limit(10).all()
    for r in rows:
        print(r.id, r.name, r.email, r.phone, r.gender)
