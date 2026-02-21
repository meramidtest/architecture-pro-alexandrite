# Task3.1 — два сервиса + OpenTelemetry (один trace на цепочку вызовов)

![Task3.1 Img.png](Task3.1%20Img.png)

В этой задаче реализованы два сервиса:

- `service-a`: `GET /calculate` — вызывает `service-b` и считает сумму.
- `service-b`: `GET /orders` — отдаёт тестовые “заказы”.

Оба сервиса используют **OpenTelemetry SDK** и экспортируют трейсы в **Jaeger**.  
Ключевое: при вызове `service-a` → `service-b` весь путь попадает **в один trace** за счёт автоматического прокидывания контекста (W3C `traceparent`) через HTTP.

## Структура

- `services/service-a` — код + Dockerfile
- `services/service-b` — код + Dockerfile
- `k8s/services.yaml` — Deployments/Services
- `k8s/jaeger-instance.yaml` — Jaeger CR (нужен установленный jaeger-operator)

## Сборка образов (локально)

Из корня репозитория:

```bash
docker build -t service-a:latest architecture-pro-alexandrite/Task3/services/service-a
docker build -t service-b:latest architecture-pro-alexandrite/Task3/services/service-b
```

Если используете `kind`/`minikube`, не забудьте загрузить образы в кластер (пример для kind):

```bash
kind load docker-image service-a:latest
kind load docker-image service-b:latest
```

## Деплой в Kubernetes

1) Поднимите Jaeger (требуется установленный `jaeger-operator`):

```bash
kubectl apply -f architecture-pro-alexandrite/Task3/k8s/jaeger-instance.yaml
```

2) Поднимите сервисы:

```bash
kubectl apply -f architecture-pro-alexandrite/Task3/k8s/services.yaml
```

## Проверка

1) Пробросьте порт на `service-a` и вызовите ручку:

```bash
kubectl port-forward svc/service-a 8080:8080
curl -s http://localhost:8080/calculate
```

2) Откройте Jaeger UI (обычно сервис `simplest-query` на `16686`):

```bash
kubectl port-forward svc/simplest-query 16686:16686
```

В UI найдите trace по сервису `service-a`: внутри будут spans для:

- входящего `GET /calculate` (server span)
- исходящего вызова `GET /orders` (client span)
- входящего `GET /orders` в `service-b` (server span)

## Настройки OTel (env)

В `k8s/services.yaml` заданы:

- `OTEL_EXPORTER_JAEGER_ENDPOINT`: `http://simplest-collector:14268/api/traces`
- `OTEL_SERVICE_NAME`: `service-a` / `service-b`
- `SERVICE_B_URL`: `http://service-b:8080` (только для `service-a`)

