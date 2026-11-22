# Диаграммы Mermaid

Функциональная карта ниже не является нативной UML use case диаграммой. Flowchart используется также для приближённого представления деятельности, компонентов, пакетов и развёртывания. Канонические UML-исходники находятся в PlantUML. Диаграммы объектов даны только в PlantUML; требование полного дублирования объектов в Mermaid требует согласования, подмена объектов классами не заявляется.

## Функциональная карта
```mermaid
flowchart LR
 P[Пассажир] --> U1[UC-01 Оформление]
 P --> U2[UC-02 Оплата и выпуск]
 P --> U3[UC-03 Офлайн-показ]
 P --> U4[UC-04 Возврат]
 C[Контролёр] --> U5[UC-05 Допуск]
 A[Администратор] --> U6[Изменение рейса]
 S[Поддержка] --> U7[Проблемный заказ]
```
## Деятельность: покупка
```mermaid
flowchart TD
 A[Оформление] --> B{Резерв подтверждён?}
 B -->|Нет| C[Отказ или проверка]
 B -->|Да| D[Оплата]
 D --> E{Проверенный результат}
 E -->|Отказ или неизвестно| F[Отказ или ожидание]
 E -->|Подтверждён| G{Место закреплено?}
 G -->|Нет| H[Разбор без повторной оплаты]
 G -->|Да| I[Выпуск]
 I --> J{Успех?}
 J -->|Да| K[Билет]
 J -->|Нет| H
```
## Деятельность: возврат
```mermaid
flowchart TD
 A[Расчёт условий] --> B{Подтверждение пассажира}
 B -->|Нет| C[Без изменений]
 B -->|Да| D{Одобрено?}
 D -->|Нет| E[Причина отказа]
 D -->|Да| F[Аннулирование]
 F --> G{Подтверждено?}
 G -->|Нет| H[Ожидание или разбор]
 G -->|Да| I[Денежный возврат]
 I --> J[Отдельное состояние провайдера]
```
## Деятельность: допуск
```mermaid
flowchart TD
 A[Сканирование] --> B{Права и билет корректны?}
 B -->|Нет| C[Отказ]
 B -->|Да| D[Условная регистрация допуска]
 D --> E{Первый допуск?}
 E -->|Да| F[Успех]
 E -->|Нет| C
```
## Классы: sales
```mermaid
classDiagram
class Trip {
  +String tripId
  +String departure
}
class Order {
  +String orderId
  +String amount
  +String status
}
class Reservation {
  +String reservationId
  +String expiresAt
  +String status
}
Trip "1" -- "0..*" Order
Order "1" -- "0..1" Reservation
```
## Классы: payments
```mermaid
classDiagram
class OrderRef {
  +String orderId
}
class Payment {
  +String paymentId
  +String providerOperationId
  +String status
}
class PaymentResult {
  +String resultId
  +String verifiedAt
}
OrderRef "1" -- "0..*" Payment
Payment "1" -- "0..*" PaymentResult
```
## Классы: tickets
```mermaid
classDiagram
class Ticket {
  +String ticketId
  +String status
  +String qrPayload
}
class Admission {
  +String admissionId
  +String registeredAt
}
class LocalTicket {
  +String ticketId
  +String lastSyncAt
}
Ticket "1" -- "0..1" Admission
Ticket "1" -- "0..*" LocalTicket
```
## Классы: refunds
```mermaid
classDiagram
class TicketRef {
  +String ticketId
}
class Refund {
  +String refundId
  +String amount
  +String decision
  +String moneyStatus
}
class RefundAttempt {
  +String attemptId
  +String providerOperationId
  +String status
}
TicketRef "1" -- "0..*" Refund
Refund "1" -- "0..*" RefundAttempt
```
## Классы: notifications
```mermaid
classDiagram
class TripChange {
  +String changeId
  +String tripId
}
class Notification {
  +String notificationId
  +String channel
  +String status
}
class DeliveryAttempt {
  +String attemptId
  +String status
}
TripChange "1" -- "0..*" Notification
Notification "1" -- "0..*" DeliveryAttempt
```
## Последовательность: order
```mermaid
sequenceDiagram
Client->>API: Подтвердить оформление
API->>DB: Создать заказ
API->>Carrier: Зарезервировать место
Carrier->>API: Подтверждение / отказ / неизвестно
API->>DB: Сохранить состояние
API->>Client: Заказ и резерв
```
## Последовательность: payment
```mermaid
sequenceDiagram
Client->>API: Начать оплату
API->>DB: Проверить резерв; создать попытку
API->>Provider: Инициировать оплату
Provider->>API: Внешний результат
API->>Provider: Проверить результат по протоколу
API->>DB: Дедупликация и фиксация
API->>Carrier: Выпустить при выполнении условий
Carrier->>API: Результат выпуска
API->>DB: Сохранить отдельные состояния
API->>Client: Билет или оформление
```
## Последовательность: offline
```mermaid
sequenceDiagram
Passenger->>Mobile: Открыть билет без сети
Mobile->>LocalStore: Прочитать сохранённый билет
LocalStore->>Mobile: QR и lastSyncAt
Mobile->>Passenger: Копия и предупреждение
```
## Последовательность: refund
```mermaid
sequenceDiagram
Client->>API: Подтвердить возврат
API->>Carrier: Проверить условия
Carrier->>API: Одобрение или отказ
API->>DB: Сохранить решение
API->>Carrier: Аннулировать при одобрении
Carrier->>API: Подтвердить аннулирование
API->>Provider: Возврат при разрешённом переходе
Provider->>API: Результат
API->>DB: Зафиксировать проверенный результат
```
## Последовательность: boarding
```mermaid
sequenceDiagram
Inspector->>API: QR и рейс
API->>DB: Проверить права и билет
API->>DB: Условно зарегистрировать первый допуск
DB->>API: Успех или конфликт
API->>Inspector: Допуск или причина отказа
```
## Компоненты
```mermaid
flowchart LR
HTTP --> Access
HTTP --> Orders
HTTP --> Payments
HTTP --> Tickets
Payments --> Tickets
Orders --> Adapters
Payments --> Adapters
Tickets --> Adapters
Jobs --> Adapters
Orders --> Repositories
Payments --> Repositories
Tickets --> Repositories
Repositories --> PostgreSQL
```
## Пакеты
```mermaid
flowchart LR
api --> access
api --> catalog
api --> sales
api --> billing
api --> ticketing
billing --> ticketing
sales --> integrations
billing --> integrations
ticketing --> integrations
sales --> persistence
billing --> persistence
ticketing --> persistence
```
## Развёртывание
```mermaid
flowchart LR
Mobile[Flutter на устройстве] -->|HTTPS| API[FastAPI на сервере]
Web[React в браузере] -->|HTTPS| API
Mobile --> Local[Локальная копия]
API --> DB[(PostgreSQL)]
API --> Carrier[Перевозчик]
API --> Payment[Платёжный сервис]
API --> Notify[Сервис уведомлений]
```
## ERD
```mermaid
erDiagram
 Trip ||--o{ Seat : contains
 Trip ||--o{ Order : selected
 Order ||--o| Reservation : reserves
 Seat ||--o{ Reservation : history
 Order ||--o{ Payment : attempts
 Order ||--o| Ticket : issues
 Ticket ||--o{ Refund : requests
 Ticket ||--o| Admission : admits
 Order {
  uuid orderId PK
  uuid tripId FK
  decimal amount
  string currency
  string status
 }
 Reservation {
  uuid reservationId PK
  uuid orderId FK
  uuid seatId FK
  datetime expiresAt
  string status
 }
 Payment {
  uuid paymentId PK
  uuid orderId FK
  string providerOperationId
  string status
 }
 Ticket {
  uuid ticketId PK
  uuid orderId FK
  string status
 }
 Refund {
  uuid refundId PK
  uuid ticketId FK
  string decision
  string cancellationStatus
  string moneyStatus
 }
 Admission {
  uuid admissionId PK
  uuid ticketId FK
  datetime registeredAt
 }
```
