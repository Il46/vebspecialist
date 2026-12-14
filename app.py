import os
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, abort, current_app, g, redirect, render_template, request, url_for


SERVICES = [
    {"slug": "cleaning", "name": "Уборка", "icon": "✦"},
    {"slug": "plumbing", "name": "Сантехника", "icon": "◉"},
    {"slug": "electricity", "name": "Электрика", "icon": "ϟ"},
    {"slug": "repair", "name": "Ремонт", "icon": "⌂"},
    {"slug": "appliances", "name": "Ремонт техники", "icon": "▣"},
    {"slug": "beauty", "name": "Красота", "icon": "✿"},
]

SPECIALISTS = [
    ("anna", "Анна Петрова", "cleaning", "Уборка квартир", 4.9, 128, 1800, "Работает по всему городу", "АП", "peach"),
    ("sergey", "Сергей Волков", "plumbing", "Сантехник", 5.0, 94, 1200, "Выезд за 40 минут", "СВ", "blue"),
    ("marina", "Марина Смирнова", "cleaning", "Генеральная уборка", 4.9, 76, 2500, "Бережно и с заботой", "МС", "green"),
    ("alexey", "Алексей Орлов", "electricity", "Электрик", 4.8, 63, 1500, "Опыт более 10 лет", "АО", "lilac"),
    ("dmitry", "Дмитрий Соколов", "repair", "Мастер на час", 4.9, 112, 1000, "Мелкий ремонт и сборка", "ДС", "sand"),
    ("elena", "Елена Морозова", "beauty", "Мастер маникюра", 5.0, 51, 2000, "Выезд на дом", "ЕМ", "rose"),
    ("igor", "Игорь Кузнецов", "appliances", "Ремонт стиральных машин", 4.8, 87, 1600, "Гарантия на работу", "ИК", "mint"),
    ("olga", "Ольга Васильева", "cleaning", "Поддерживающая уборка", 4.9, 104, 1500, "Свои средства и инвентарь", "ОВ", "yellow"),
]


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key"),
        DATABASE=os.environ.get(
            "DATABASE", str(Path(app.instance_path) / "domashka.sqlite")
        ),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    initialize_database(app)

    @app.teardown_appcontext
    def close_database(_error=None):
        database = g.pop("database", None)
        if database is not None:
            database.close()

    @app.get("/")
    def index():
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        sql = "SELECT * FROM specialists WHERE 1 = 1"
        parameters = []
        if category in {service["slug"] for service in SERVICES}:
            sql += " AND category = ?"
            parameters.append(category)
        if query:
            sql += " AND (CASEFOLD(name) LIKE CASEFOLD(?) OR CASEFOLD(specialty) LIKE CASEFOLD(?) OR category IN (SELECT slug FROM service_names WHERE CASEFOLD(name) LIKE CASEFOLD(?)))"
            search_term = f"%{query}%"
            parameters.extend((search_term, search_term, search_term))
        sql += " ORDER BY rating DESC, review_count DESC"
        specialists = get_database().execute(sql, parameters).fetchall()
        return render_template(
            "index.html",
            services=SERVICES,
            specialists=specialists,
            selected_category=category,
            query=query,
        )

    @app.route("/order", methods=["GET", "POST"])
    def order():
        database = get_database()
        specialist_id = request.values.get("specialist", "").strip()
        specialist = None
        if specialist_id:
            specialist = database.execute(
                "SELECT * FROM specialists WHERE id = ?", (specialist_id,)
            ).fetchone()
            if specialist is None:
                abort(404)

        selected_category = request.values.get(
            "category", specialist["category"] if specialist else ""
        )
        selected_service = next(
            (service for service in SERVICES if service["slug"] == selected_category),
            None,
        )
        errors = []
        form = request.form if request.method == "POST" else {}

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()
            visit_date = request.form.get("visit_date", "").strip()
            preferred_time = request.form.get("preferred_time", "").strip()
            comment = request.form.get("comment", "").strip()

            if len(name) < 2:
                errors.append("Укажите имя (не менее двух символов).")
            if sum(character.isdigit() for character in phone) < 10:
                errors.append("Укажите корректный номер телефона.")
            if len(address) < 5:
                errors.append("Укажите адрес, где нужна услуга.")
            try:
                parsed_date = date.fromisoformat(visit_date)
                if parsed_date < date.today():
                    errors.append("Дата заказа не может быть в прошлом.")
            except ValueError:
                errors.append("Выберите дату заказа.")
            if selected_service is None:
                errors.append("Выберите услугу.")

            if not errors:
                cursor = database.execute(
                    """
                    INSERT INTO orders
                        (specialist_id, service, customer_name, phone, address,
                         visit_date, preferred_time, comment)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        specialist["id"] if specialist else None,
                        selected_service["name"],
                        name,
                        phone,
                        address,
                        visit_date,
                        preferred_time or None,
                        comment,
                    ),
                )
                database.commit()
                return redirect(url_for("order_success", order_id=cursor.lastrowid))

        return render_template(
            "order.html",
            services=SERVICES,
            specialist=specialist,
            selected_service=selected_service,
            errors=errors,
            form=form,
            today=date.today().isoformat(),
        )

    @app.get("/order/<int:order_id>/success")
    def order_success(order_id):
        order_row = get_database().execute(
            "SELECT id, service, visit_date FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if order_row is None:
            abort(404)
        return render_template("success.html", order=order_row)

    return app


def get_database():
    if "database" not in g:
        g.database = sqlite3.connect(current_app.config["DATABASE"])
        g.database.row_factory = sqlite3.Row
        g.database.execute("PRAGMA foreign_keys = ON")
        g.database.create_function("CASEFOLD", 1, str.casefold)
    return g.database


def initialize_database(app):
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.execute("PRAGMA foreign_keys = ON")
    connection.create_function("CASEFOLD", 1, str.casefold)
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS service_names (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS specialists (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL REFERENCES service_names(slug),
            specialty TEXT NOT NULL,
            rating REAL NOT NULL,
            review_count INTEGER NOT NULL,
            price INTEGER NOT NULL,
            tagline TEXT NOT NULL,
            initials TEXT NOT NULL,
            avatar_color TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            specialist_id TEXT REFERENCES specialists(id),
            service TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            visit_date TEXT NOT NULL,
            preferred_time TEXT,
            comment TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    connection.executemany(
        "INSERT OR IGNORE INTO service_names (slug, name) VALUES (?, ?)",
        [(service["slug"], service["name"]) for service in SERVICES],
    )
    connection.executemany(
        """
        INSERT OR IGNORE INTO specialists
            (id, name, category, specialty, rating, review_count, price,
             tagline, initials, avatar_color)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        SPECIALISTS,
    )
    connection.commit()
    connection.close()


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
