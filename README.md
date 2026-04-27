# Światło — symulacja sterowania oświetleniem przez MQTT

Projekt symuluje komunikację aplikacji webowej (FastAPI) z prostymi urządzeniami
(włączniki światła) za pomocą protokołu MQTT. Aplikacja webowa zarządza stanem
oraz statystykami, a oddzielny proces *controller* gra rolę symulowanego
sterownika oświetlenia, odpowiadającego na rejestracje i komendy.

## Architektura

Obie aplikacje są zbudowane w architekturze trójwarstwowej.

### `webapp/` (FastAPI)

| Warstwa        | Moduł                            | Odpowiedzialność                                  |
| -------------- | -------------------------------- | ------------------------------------------------- |
| Prezentacja    | `webapp/api/`                    | Routery HTTP, walidacja, mapowanie błędów         |
| Logika biznesu | `webapp/services/`               | Rejestracja, sterowanie stanem, statystyki        |
| Dostęp do danych | `webapp/repositories/`         | SQLAlchemy + SQLite (`Switch`, `StateEvent`)      |
| Integracja     | `webapp/mqtt/`                   | `MqttGateway` (publish), `MqttRouter` (subscribe) |

### `controller/` (symulator)

| Warstwa        | Moduł                            | Odpowiedzialność                                  |
| -------------- | -------------------------------- | ------------------------------------------------- |
| Adapter MQTT   | `controller/mqtt/`               | `ControllerRouter` (in), `MqttNotifier` (out)     |
| Logika biznesu | `controller/services/`           | Rejestracja, zmiana stanu urządzenia              |
| Domena + dane  | `controller/domain/`, `controller/repositories/` | Encja `Device`, repozytorium in-memory |

`shared/topics.py` definiuje kontrakt topiców MQTT używany po obu stronach.

## Kontrakt MQTT

| Topic                          | Kierunek           | Payload                          |
| ------------------------------ | ------------------ | -------------------------------- |
| `switches/register/request`    | webapp → sterownik | `{"uuid": "...", "name": "..."}` |
| `switches/register/ack`        | sterownik → webapp | `{"uuid": "...", "name": "..."}` |
| `switches/{uuid}/cmd`          | webapp → sterownik | `on` lub `off`                   |
| `switches/{uuid}/state`        | sterownik → webapp | `on` lub `off`                   |

QoS 1 dla wszystkich publikacji. Rejestracja jest finalizowana po stronie webappa
dopiero po odebraniu `register/ack` (z timeoutem `REGISTER_ACK_TIMEOUT`, domyślnie 5 s).

## Uruchomienie

### 1. Broker MQTT

W repo jest gotowy `docker-compose.yml` z brokerem Eclipse Mosquitto:

```bash
docker compose up -d broker
```

(Można też użyć dowolnego innego brokera słuchającego na `localhost:1883`.)

### 2. Środowisko Pythona

```bash
python -m venv .venv
.venv\Scripts\activate           # Windows
# source .venv/bin/activate      # Linux / macOS
pip install -r requirements.txt
```

### 3. Symulator sterownika

```bash
python -m controller.main
```

### 4. Aplikacja webowa

```bash
python -m webapp
```

`python -m webapp` jest preferowanym entrypointem — ustawia
`WindowsSelectorEventLoopPolicy` zanim uvicorn utworzy pętlę zdarzeń, co jest
wymagane przez aiomqtt/paho na Windows. Na Linux/macOS równoważnie można użyć
`uvicorn webapp.main:app --reload`.

Dokumentacja interaktywna: http://localhost:8000/docs.

## API

| Metoda | Ścieżka                  | Opis                                                 |
| ------ | ------------------------ | ---------------------------------------------------- |
| POST   | `/switches`              | Rejestruje nowy włącznik (czeka na ack przez MQTT)   |
| GET    | `/switches`              | Listuje zarejestrowane włączniki                     |
| GET    | `/switches/{uuid}`       | Szczegóły włącznika                                  |
| PUT    | `/switches/{uuid}/state` | Wysyła komendę `on` / `off` przez MQTT               |
| GET    | `/stats`                 | Statystyki czasu pracy wszystkich włączników         |
| GET    | `/stats/{uuid}`          | Statystyki konkretnego włącznika                     |
| GET    | `/health`                | Stan aplikacji i połączenia z brokerem               |

Statystyki są wyliczane z historii zdarzeń `StateEvent`. `total_on_seconds`
sumuje wszystkie zakończone interwały `ON→OFF` plus aktualnie trwający interwał,
jeśli włącznik nadal świeci.

## Konfiguracja (zmienne środowiskowe)

| Zmienna                  | Domyślna wartość                       | Opis                                  |
| ------------------------ | -------------------------------------- | ------------------------------------- |
| `MQTT_HOST`              | `localhost`                            | Host brokera                          |
| `MQTT_PORT`              | `1883`                                 | Port brokera                          |
| `MQTT_RECONNECT_DELAY`   | `3.0`                                  | Pauza przed rekonekcją                |
| `REGISTER_ACK_TIMEOUT`   | `5.0`                                  | Timeout potwierdzenia rejestracji (s) |
| `DATABASE_URL`           | `sqlite+aiosqlite:///./webapp.db`      | URL bazy danych SQLAlchemy            |
| `LOG_LEVEL`              | `INFO`                                 | Poziom logowania                      |

## Przykładowy scenariusz

```bash
# rejestracja nowego włącznika
curl -X POST http://localhost:8000/switches \
     -H "Content-Type: application/json" \
     -d '{"name": "Salon"}'

# włączenie światła
curl -X PUT http://localhost:8000/switches/<uuid>/state \
     -H "Content-Type: application/json" \
     -d '{"state": "on"}'

# statystyki
curl http://localhost:8000/stats/<uuid>
```

W oknie kontrolera zobaczysz logi typu:

```
[REGISTER] uuid=... name='Salon'
[CMD] uuid=... off -> on
```
