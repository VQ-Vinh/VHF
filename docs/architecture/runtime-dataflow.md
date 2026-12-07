# Sơ đồ tổng quát PRANA ELEX

PRANA ELEX dùng kiến trúc Cloud-first. Windows Laptop và Raspberry Pi chạy cùng
Station Runtime; Android điều khiển RX, xem Live và
History. Windows Desktop là Operator Console: nó không chạy Station Runtime mà
gắn vào Station từ xa qua `/v1/operator/*`, giữ control lease độc quyền và xem
Live VHF bằng REST polling — xem [operator-console.md](operator-console.md).

Hệ thống chỉ thu (RX). TX đã được gỡ khỏi sản phẩm vì luật hàng hải không cho
can thiệp vào mạch phát của máy VHF: Station không nối vào mạch PTT và không
phát audio ra radio.

```mermaid
flowchart LR
    VHF_RX[VHF receiver] -->|Audio input| ST

    subgraph ST[Station Runtime]
        RX[RX worker\nVAD + segment]
    end

    RX -->|Signed RX WAV| API

    subgraph CLOUD[PRANA Cloud]
        API[Public API]
        FS[(Registry, state, history)]
        GEM[Gemini\ntranscription + translation]
        GCS[(RX audio archive)]
        API --> FS
        API --> GEM
        API --> GCS
    end

    AUTH[Firebase Auth] --> APP
    APP[Flutter Android App] -->|Control, history| API
    API -->|Live/History/status| APP

    ADMIN[Web Admin] -->|IAP| ADMINSVC[Admin service]
    ADMINSVC --> FS
    LABEL[Station QR label] -. Activation/claim .-> APP
    LABEL -. Provision identity .-> ST
```

## Các luồng chính

1. **RX:** VHF đưa audio vào Station. RX worker chạy VAD, chia segment, snapshot
   target language và gửi WAV đã ký tới API.
2. **Xử lý RX:** API xác thực Station, gọi Gemini, archive WAV/result và trả Live
   hoặc History cho đúng owner.
3. **Điều khiển:** Android gửi Start/Stop, ngôn ngữ và audio settings qua REST.
   Station poll desired state và gửi heartbeat.
4. **History:** màn History chỉ hiển thị RX; API áp dụng timezone, entitlement
   và ownership.

## Ranh giới tin cậy

- Station dùng Ed25519 identity, không lưu Firebase refresh token và không gọi
  trực tiếp Gemini, Firestore hoặc Cloud Storage.
- Android dùng Firebase token; không ghi trực tiếp private collections hoặc
  nhận Cloud object path.
- API xác thực ownership ở mọi endpoint audio/history và quản lý idempotency.
- Web Admin là deployment riêng, được bảo vệ bởi IAP, allowlist, CSRF và audit.
