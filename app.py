from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session
from models import db, Employer, Employee, ClientCompany, EmployeeDocument
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = "kehitysavain"

# Konfiguroi tietokanta
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hr_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# yhdistetään tietokanta sovellukseen (flaskiin)
db.init_app(app)

# luodaan tietokannan taulut
with app.app_context():
    db.create_all()

    if Employer.query.count() == 0:
        employer = Employer(
            name="Yritys X",
            business_id="1234567-8",
            contact_person="Testi Henkilö",
            email="testi@yritysx.fi",
            phone="0401234567",
            employer_type="own_company"
        )

        db.session.add(employer)
        db.session.commit()

    if Employee.query.count() == 0:
        employer = Employer.query.first()
        client_company = ClientCompany.query.first()
        
        employee = Employee(
            first_name="Matti",
            last_name="Meikäläinen",
            address="Testikatu 1",
            postal_code="00100",
            city="Helsinki",
            personal_id="010101-123A",
            tax_number="123456789012",
            status="aktiivinen",
            employer_id=employer.id,
            client_company_id=client_company.id if client_company else None,
            evaluation="Hyvä työntekijä"
        )

        db.session.add(employee)
        db.session.commit()

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def index():
    if "username" not in session:
        return redirect("/login")

    return redirect("/dashboard")

    employee_count = Employee.query.count()
    active_employee_count = Employee.query.filter_by(status="Aktiivinen").count()
    employer_count = Employer.query.count()
    client_company_count = ClientCompany.query.count()

    newest_employees = Employee.query.order_by(Employee.id.desc()).limit(5).all()
    employers = Employer.query.all()
    client_companies = ClientCompany.query.all()

    return render_template(
        "dashboard.html",
        employee_count=employee_count,
        active_employee_count=active_employee_count,
        employer_count=employer_count,
        client_company_count=client_company_count,
        newest_employees=newest_employees,
        employers=employers,
        client_companies=client_companies
    )

@app.route('/employees')
def employees():
    employer_id = request.args.get('employer_id')
    client_company = request.args.get('client_company')
    sort = request.args.get('sort', 'name')

    query = Employee.query

    if employer_id:
        query = query.filter_by(employer_id=employer_id)

    if client_company:
        query = query.filter_by(client_company_id=client_company)

    if sort == 'start_date_newest':
        query = query.order_by(Employee.start_date.desc())
    elif sort == 'start_date_oldest':
        query = query.order_by(Employee.start_date.asc())
    else:
        query = query.order_by(Employee.last_name.asc(), Employee.first_name.asc())

    employees = query.all()
    employers = Employer.query.order_by(Employer.name.asc()).all()

    client_companies = ClientCompany.query.order_by(ClientCompany.name.asc()).all()

    return render_template(
        'employees.html',
        employees=employees,
        employers=employers,
        client_companies=client_companies,
        selected_employer_id=employer_id,
        selected_client_company=client_company,
        selected_sort=sort
    )

@app.route('/employees/add', methods=['GET', 'POST'])
def add_employee():
    employers = Employer.query.order_by(Employer.name.asc()).all()
    client_companies = ClientCompany.query.order_by(ClientCompany.name.asc()).all()

    if request.method == 'POST':
        start_date_value = request.form.get('start_date')

        employee = Employee(
            first_name=request.form['first_name'],
            last_name=request.form['last_name'],
            personal_id=request.form.get('personal_id'),
            tax_number=request.form.get('tax_number'),
            status=request.form.get('status'),
            employer_id=request.form.get('employer_id'),
            client_company_id=request.form.get('client_company_id'),
            start_date=datetime.strptime(start_date_value, '%Y-%m-%d').date() if start_date_value else None
        )

        db.session.add(employee)
        db.session.commit()

        return redirect(url_for('employees'))

    return render_template(
    'add_employee.html',
    employers=employers,
    client_companies=client_companies
   )

@app.route("/employees/<int:id>")
def employee_details(id):
    employee = Employee.query.get_or_404(id)
    return render_template("employee_details.html", employee=employee)


@app.route("/employees/<int:id>/edit", methods=["GET", "POST"])
def edit_employee(id):
    employee = Employee.query.get_or_404(id)
    employers = Employer.query.order_by(Employer.name.asc()).all()
    client_companies = ClientCompany.query.order_by(ClientCompany.name.asc()).all()

    if request.method == "POST":
        employee.first_name = request.form["first_name"]
        employee.last_name = request.form["last_name"]
        employee.address = request.form.get("address")
        employee.postal_code = request.form.get("postal_code")
        employee.city = request.form.get("city")
        employee.personal_id = request.form.get("personal_id")
        employee.tax_number = request.form.get("tax_number")
        employee.status = request.form.get("status")
        employer_id = request.form.get("employer_id")
        client_company_id = request.form.get("client_company_id")

        employee.employer_id = int(employer_id) if employer_id else None
        employee.client_company_id = int(client_company_id) if client_company_id else None

        start_date_value = request.form.get("start_date")
        end_date_value = request.form.get("end_date")

        employee.start_date = datetime.strptime(start_date_value, "%Y-%m-%d").date() if start_date_value else None
        employee.end_date = datetime.strptime(end_date_value, "%Y-%m-%d").date() if end_date_value else None

        employee.evaluation = request.form.get("evaluation")

        document = request.files.get("document")

        if document and document.filename:
            original_filename = document.filename
            safe_filename = secure_filename(original_filename)

            filename = f"employee_{employee.id}_{safe_filename}"
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

            document.save(file_path)

            employee_document = EmployeeDocument(
                filename=filename,
                original_filename=original_filename,
                employee_id=employee.id
            )

            db.session.add(employee_document)

        db.session.commit()

        return redirect(f"/employees/{employee.id}")

    return render_template(
    "edit_employee.html",
    employee=employee,
    employers=employers,
    client_companies=client_companies
    )


@app.route("/employees/<int:id>/delete", methods=["POST"])
def delete_employee(id):
    employee = Employee.query.get_or_404(id)

    db.session.delete(employee)
    db.session.commit()

    return redirect("/employees")

@app.route("/employers")
def employers():
    employers = Employer.query.all()
    return render_template("employers.html", employers=employers)


@app.route("/employers/add", methods=["GET", "POST"])
def add_employer():
    if request.method == "POST":
        new_employer = Employer(
            name=request.form["name"],
            business_id=request.form.get("business_id"),
            contact_person=request.form.get("contact_person"),
            email=request.form.get("email"),
            phone=request.form.get("phone"),
            employer_type=request.form.get("employer_type")
        )

        db.session.add(new_employer)
        db.session.commit()

        return redirect("/employers")

    return render_template("add_employer.html")

@app.route("/employers/<int:id>")
def employer_details(id):
    employer = Employer.query.get_or_404(id)
    return render_template("employer_details.html", employer=employer)

@app.route("/employers/<int:id>/edit", methods=["GET", "POST"])
def edit_employer(id):
    employer = Employer.query.get_or_404(id)

    if request.method == "POST":
        employer.name = request.form["name"]
        employer.business_id = request.form.get("business_id")
        employer.contact_person = request.form.get("contact_person")
        employer.email = request.form.get("email")
        employer.phone = request.form.get("phone")
        employer.employer_type = request.form.get("employer_type")

        db.session.commit()

        return redirect(f"/employers/{employer.id}")

    return render_template("edit_employer.html", employer=employer)

@app.route("/employers/<int:id>/delete", methods=["POST"])
def delete_employer(id):
    employer = Employer.query.get_or_404(id)

    db.session.delete(employer)
    db.session.commit()

    return redirect("/employers")

@app.route("/client-companies")
def client_companies():
    client_companies = ClientCompany.query.order_by(ClientCompany.name).all()
    return render_template(
        "client_companies.html",
        client_companies=client_companies
    )

@app.route("/client-companies/add", methods=["GET", "POST"])
def add_client_company():
    if request.method == "POST":
        company = ClientCompany(
            name=request.form["name"],
            business_id=request.form.get("business_id"),
            contact_person=request.form.get("contact_person"),
            email=request.form.get("email"),
            phone=request.form.get("phone"),
            address=request.form.get("address"),
            postal_code=request.form.get("postal_code"),
            city=request.form.get("city")
        )

        db.session.add(company)
        db.session.commit()

        return redirect("/client-companies")

    return render_template("add_client_company.html")

@app.route("/client-companies/<int:id>")
def client_company_details(id):
    company = ClientCompany.query.get_or_404(id)
    return render_template("client_company_details.html", company=company)


@app.route("/client-companies/<int:id>/edit", methods=["GET", "POST"])
def edit_client_company(id):
    company = ClientCompany.query.get_or_404(id)

    if request.method == "POST":
        company.name = request.form["name"]
        company.business_id = request.form.get("business_id")
        company.contact_person = request.form.get("contact_person")
        company.email = request.form.get("email")
        company.phone = request.form.get("phone")
        company.address = request.form.get("address")
        company.postal_code = request.form.get("postal_code")
        company.city = request.form.get("city")

        db.session.commit()

        return redirect(f"/client-companies/{company.id}")

    return render_template("edit_client_company.html", company=company)


@app.route("/client-companies/<int:id>/delete", methods=["POST"])
def delete_client_company(id):
    company = ClientCompany.query.get_or_404(id)

    db.session.delete(company)
    db.session.commit()

    return redirect("/client-companies")

@app.route("/dashboard")
def dashboard():
    employee_count = Employee.query.count()

    active_employee_count = Employee.query.filter_by(status="Aktiivinen").count()
    on_leave_employee_count = Employee.query.filter_by(status="Lomalla").count()
    ended_employee_count = Employee.query.filter_by(status="Lopettanut").count()
    inactive_employee_count = Employee.query.filter_by(status="Ei aktiivinen").count()

    employer_count = Employer.query.count()

    client_company_count = ClientCompany.query.count()

    newest_employees = Employee.query.order_by(
        Employee.id.desc()
    ).limit(5).all()

    employers = Employer.query.all()

    client_companies = ClientCompany.query.all()

    return render_template(
        "dashboard.html",
        employee_count=employee_count,
        active_employee_count=active_employee_count,
        employer_count=employer_count,
        client_company_count=client_company_count,
        newest_employees=newest_employees,
        employers=employers,
        client_companies=client_companies,
        on_leave_employee_count=on_leave_employee_count,
        ended_employee_count=ended_employee_count,
        inactive_employee_count=inactive_employee_count
    )

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin"
    },
    "test_admin": {
        "password": "test123",
        "role": "test_admin"
    }
}

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = USERS.get(username)

        if user and user["password"] == password:
            session["username"] = username
            session["role"] = user["role"]
            return redirect("/")

        error = "Virheellinen käyttäjätunnus tai salasana"

    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(debug=True)