# Домашка

Веб-платформа для поиска специалистов и заказа бытовых услуг. Приложение на Flask показывает каталог, поддерживает поиск и фильтрацию, принимает заявки и сохраняет их в SQLite.

## Запуск с нуля в PowerShell

Откройте PowerShell и перейдите в папку проекта. Команда `Set-Location` нужна, если вы открыли PowerShell в другой папке:

```powershell
Set-Location "C:\Users\Admin\Documents\ChetaDelayu\udav\vebspecialist"
```

Убедитесь, что попали в папку проекта:

```powershell
Get-Location
Get-ChildItem
```

В списке должны быть `app.py` и `requirements.txt`. Теперь создайте виртуальное окружение прямо в папке проекта, установите зависимости и запустите сайт:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Откройте http://127.0.0.1:5000 в браузере. Чтобы остановить сервер, вернитесь в окно PowerShell и нажмите `Ctrl+C`.

Если папка `.venv` уже создана в проекте, повторно выполнять `py -m venv .venv` не нужно — выполните команды установки зависимостей и запуска.

## Проверки

Из папки проекта выполните:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Данные и развёртывание

База данных создаётся автоматически в `instance\domashka.sqlite`. Для другого пути задайте переменную окружения `DATABASE`. Для развёртывания задайте уникальный `SECRET_KEY` и используйте production WSGI-сервер; встроенный сервер предназначен только для локального запуска.
