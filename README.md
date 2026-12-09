# AskSpace · ДЗ5

Сайт вопросов и ответов на Django 5.2, PostgreSQL и Bootstrap.

## Запуск

В каталоге с manage.py выполните команды. Нужны Python 3 и Docker Compose v2.

~~~sh
python3 init_env.py
docker compose up -d --build
docker compose ps
~~~

Откройте [AskSpace](http://localhost:8000/). При старте web применяет миграции и собирает статику.
Скрипт добавляет недостающие переменные в .env.local и .env.docker и сохраняет старые значения.
Для демонстрационной базы выполните один раз на пустой БД
~~~sh
docker compose exec web python manage.py fill_db 2
docker compose exec web python manage.py createsuperuser
~~~

## Боковая колонка

Показываются до 10 тегов по числу вопросов за три календарных месяца и до 10 авторов
по сумме оценок вопросов и ответов, опубликованных за семь суток. При равенстве баллов имена сортируются по алфавиту.
Django заполняет пустой кеш из PostgreSQL. Время жизни записей составляет 10 минут.
Каждые 5 минут RedBeat ставит в очередь две независимые задачи обновления.
Интервал задаётся в SIDEBAR_REFRESH_SECONDS. В Redis базы 0, 1, 2 и 3 выделены под кеш, очередь, расписание и результаты.

~~~sh
docker compose logs -f beat worker
~~~

Для локальной разработки с Python 3.12 создайте окружение, установите зависимости через
pip install -r requirements.txt и запустите db и redis из Compose. Выполните python manage.py migrate.
В отдельных терминалах запустите python manage.py runserver, celery -A application worker -l INFO и celery -A application beat -l INFO.

## Почта

После сохранения ответа worker отправляет автору вопроса текст и ссылку на ответ.
Проверьте письмо в [MailDev](http://localhost:1080/). При локальном запуске поднимите также сервис maildev.
