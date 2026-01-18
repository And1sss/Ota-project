from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    BooleanField,
    SelectField,
    SubmitField,
    FloatField,
)
from wtforms.validators import DataRequired, Length, NumberRange

from wtforms import PasswordField
from wtforms.validators import EqualTo

class LoginForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=4, max=128)])
    submit = SubmitField("Войти")

class RegisterForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=4, max=128)])
    password2 = PasswordField("Повтор пароля", validators=[DataRequired(), EqualTo("password", message="Пароли не совпадают")])
    submit = SubmitField("Создать администратора")



class ProviderForm(FlaskForm):
    name = StringField(
        "Название поставщика",
        validators=[DataRequired(), Length(min=2, max=120)]
    )

    type = SelectField(
        "Тип",
        choices=[
            ("airline", "Авиакомпания"),
            ("hotel", "Отель / сеть"),
            ("gds", "GDS / агрегатор"),
            ("other", "Другое"),
        ],
        validators=[DataRequired()],
    )

    is_active = BooleanField("Активен", default=True)
    submit = SubmitField("Сохранить")


class ServiceForm(FlaskForm):
    provider_id = SelectField(
        "Поставщик",
        coerce=int,
        validators=[DataRequired()]
    )

    category = SelectField(
        "Категория",
        choices=[
            ("flight", "Авиабилеты"),
            ("hotel", "Отели"),
            ("tour", "Туры"),
            ("insurance", "Страхование"),
            ("other", "Другое"),
        ],
        validators=[DataRequired()],
    )

    title = StringField(
        "Название услуги",
        validators=[DataRequired(), Length(min=2, max=160)]
    )

    price = FloatField(
        "Цена",
        validators=[DataRequired(), NumberRange(min=0)]
    )

    currency = SelectField(
        "Валюта",
        choices=[("RUB", "RUB"), ("USD", "USD"), ("EUR", "EUR")],
        validators=[DataRequired()],
    )

    is_active = BooleanField("Активна", default=True)
    submit = SubmitField("Сохранить")
