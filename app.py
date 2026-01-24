import os
from functools import wraps

from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

from forms import ProviderForm, ServiceForm, LoginForm, RegisterForm

load_dotenv()

db = SQLAlchemy()




class Provider(db.Model):
    __tablename__ = "providers"
    __table_args__ = (
        db.Index("ix_providers_name", "name"),
        db.Index("ix_providers_type", "type"),
        db.Index("ix_providers_is_active", "is_active"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(30), nullable=False)
    is_active = db.Column(db.Boolean, default=True)


class AdminUser(db.Model):
    __tablename__ = "admin_users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Service(db.Model):
    __tablename__ = "services"
    __table_args__ = (
        db.Index("ix_services_title", "title"),
        db.Index("ix_services_category", "category"),
        db.Index("ix_services_provider_id", "provider_id"),
        db.Index("ix_services_is_active", "is_active"),
    )

    id = db.Column(db.Integer, primary_key=True)
    provider_id = db.Column(db.Integer, db.ForeignKey("providers.id"), nullable=False)
    provider = db.relationship("Provider", backref=db.backref("services", lazy=True))
    category = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)
    currency = db.Column(db.String(10), nullable=False, default="RUB")
    is_active = db.Column(db.Boolean, default=True)




def create_app():
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "fallback_secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///ota.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # Создаём таблицы (учебный вариант)
    with app.app_context():
        db.create_all()

    # -------------------- AUTH HELPERS --------------------

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("admin_user_id"):
                return redirect(url_for("admin_login"))
            return view(*args, **kwargs)
        return wrapped

    # -------------------- ROUTES --------------------

    @app.route("/")
    def home():
        return render_template("index.html")

    # -------------------- ADMIN: AUTH --------------------

    @app.route("/admin/register", methods=["GET", "POST"])
    def admin_register():
        

        form = RegisterForm()
        if form.validate_on_submit():
            username = form.username.data.strip()
            if AdminUser.query.filter_by(username=username).first():
                flash("Такой логин уже существует.", "warning")
            else:
                user = AdminUser(username=username)
                user.set_password(form.password.data)
                db.session.add(user)
                db.session.commit()
                flash("Администратор создан. Теперь войдите.", "success")
                return redirect(url_for("admin_login"))

        return render_template("admin/register.html", form=form)

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        form = LoginForm()
        if form.validate_on_submit():
            username = form.username.data.strip()
            user = AdminUser.query.filter_by(username=username).first()

            if user and user.check_password(form.password.data):
                session["admin_user_id"] = user.id
                flash("Вход выполнен.", "success")
                return redirect(url_for("providers_list"))

            flash("Неверный логин или пароль.", "warning")

        return render_template("admin/login.html", form=form)

    @app.route("/admin/logout", methods=["GET", "POST"])
    def admin_logout():
        session.pop("admin_user_id", None)
        flash("Вы вышли из системы.", "info")
        return redirect(url_for("admin_login"))

    # -------------------- ADMIN: Providers (CRUD) --------------------

    @app.route("/admin/providers")
    @login_required
    def providers_list():
        q = request.args.get("q", "").strip()
        if q:
            providers = (
                Provider.query
                .filter(Provider.name.ilike(f"%{q}%"))
                .order_by(Provider.id.desc())
                .all()
            )
        else:
            providers = Provider.query.order_by(Provider.id.desc()).all()
        return render_template("admin/providers_list.html", providers=providers, q=q)

    @app.route("/admin/providers/new", methods=["GET", "POST"])
    @login_required
    def provider_create():
        form = ProviderForm()
        if form.validate_on_submit():
            p = Provider(
                name=form.name.data.strip(),
                type=form.type.data,
                is_active=bool(form.is_active.data),
            )
            db.session.add(p)
            db.session.commit()
            flash("Поставщик добавлен.", "success")
            return redirect(url_for("providers_list"))
        return render_template("admin/provider_form.html", form=form, title="Добавить поставщика")

    @app.route("/admin/providers/<int:provider_id>/edit", methods=["GET", "POST"])
    @login_required
    def provider_edit(provider_id: int):
        p = Provider.query.get_or_404(provider_id)
        form = ProviderForm(obj=p)
        if form.validate_on_submit():
            p.name = form.name.data.strip()
            p.type = form.type.data
            p.is_active = bool(form.is_active.data)
            db.session.commit()
            flash("Изменения сохранены.", "success")
            return redirect(url_for("providers_list"))
        return render_template("admin/provider_form.html", form=form, title="Редактировать поставщика")

    @app.route("/admin/providers/<int:provider_id>/delete", methods=["POST"])
    @login_required
    def provider_delete(provider_id: int):
        p = Provider.query.get_or_404(provider_id)
        db.session.delete(p)
        db.session.commit()
        flash("Поставщик удалён.", "info")
        return redirect(url_for("providers_list"))

    # -------------------- ADMIN: Services (CRUD) --------------------

    def _provider_choices():
        providers = Provider.query.order_by(Provider.name.asc()).all()
        return [(p.id, f"{p.name} ({p.type})") for p in providers]

    @app.route("/admin/services")
    @login_required
    def services_list():
        q = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        provider_id = request.args.get("provider_id", "").strip()

        query = Service.query.join(Provider)

        if q:
            query = query.filter(Service.title.ilike(f"%{q}%"))
        if category:
            query = query.filter(Service.category == category)
        if provider_id.isdigit():
            query = query.filter(Service.provider_id == int(provider_id))

        services = query.order_by(Service.id.desc()).all()
        providers = Provider.query.order_by(Provider.name.asc()).all()

        return render_template(
            "admin/services_list.html",
            services=services,
            q=q,
            category=category,
            provider_id=provider_id,
            providers=providers,
        )

    @app.route("/admin/services/new", methods=["GET", "POST"])
    @login_required
    def service_create():
        form = ServiceForm()
        choices = _provider_choices()
        form.provider_id.choices = choices

        if not choices:
            flash("Сначала добавьте хотя бы одного поставщика.", "warning")
            return redirect(url_for("providers_list"))

        if form.validate_on_submit():
            s = Service(
                provider_id=form.provider_id.data,
                category=form.category.data,
                title=form.title.data.strip(),
                price=float(form.price.data),
                currency=form.currency.data,
                is_active=bool(form.is_active.data),
            )
            db.session.add(s)
            db.session.commit()
            flash("Услуга добавлена.", "success")
            return redirect(url_for("services_list"))

        return render_template("admin/service_form.html", form=form, title="Добавить услугу")

    @app.route("/admin/services/<int:service_id>/edit", methods=["GET", "POST"])
    @login_required
    def service_edit(service_id: int):
        s = Service.query.get_or_404(service_id)
        form = ServiceForm(obj=s)
        form.provider_id.choices = _provider_choices()

        if not form.provider_id.choices:
            flash("Нет поставщиков. Добавьте поставщика, затем редактируйте услуги.", "warning")
            return redirect(url_for("providers_list"))

        if form.validate_on_submit():
            s.provider_id = form.provider_id.data
            s.category = form.category.data
            s.title = form.title.data.strip()
            s.price = float(form.price.data)
            s.currency = form.currency.data
            s.is_active = bool(form.is_active.data)
            db.session.commit()
            flash("Изменения сохранены.", "success")
            return redirect(url_for("services_list"))

        return render_template("admin/service_form.html", form=form, title="Редактировать услугу")

    @app.route("/admin/services/<int:service_id>/delete", methods=["POST"])
    @login_required
    def service_delete(service_id: int):
        s = Service.query.get_or_404(service_id)
        db.session.delete(s)
        db.session.commit()
        flash("Услуга удалена.", "info")
        return redirect(url_for("services_list"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
