from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Employer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    business_id = db.Column(db.String(20))
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    employer_type = db.Column(db.String(30))

class ClientCompany(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    business_id = db.Column(db.String(20))
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(30))
    address = db.Column(db.String(200))
    postal_code = db.Column(db.String(20))
    city = db.Column(db.String(50))

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    address  = db.Column(db.String(100))
    postal_code = db.Column(db.String(20))
    city = db.Column(db.String(50))
    personal_id = db.Column(db.String(20))
    tax_number = db.Column(db.String(20))
    status = db.Column(db.String(50))
    employer_id = db.Column(db.Integer, db.ForeignKey('employer.id'))
    employer = db.relationship('Employer', backref='employees')
    client_company_id = db.Column(db.Integer, db.ForeignKey('client_company.id'))
    client_company = db.relationship('ClientCompany', backref='employees')
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    evaluation = db.Column(db.Text)

class EmployeeDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    filename = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(200), nullable=False)

    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"), nullable=False)
    employee = db.relationship("Employee", backref="documents")


