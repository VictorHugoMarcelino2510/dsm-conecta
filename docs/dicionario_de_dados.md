# Dicionário de Dados Abertos — DSM Conecta

Os dados públicos exportados em `/api/exportar` (CSV/JSON) são estritamente agregados e anonimizados em conformidade com a LGPD (Lei nº 13.709/2018).

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `data` | String (YYYY-MM-DD) | Partição diária do evento de telemetria. |
| `categoria` | String | Categoria da interação (`interacao`, `quiz`, `presenca`, `sensor`). |
| `origem` | String | Origem do produtor (`app` ou `totem`). |
| `total_eventos` | Integer | Quantidade agregada de eventos registrados no grupo. |