# Specification: Client/Server Interface — Local Client ↔ Backend Services for OAM

**Repository:** `sc-debug`  
**Target implementation repo:** `star-citizen-org-asset-manager` (OAM)  
**Status:** Design specification  
**Evidence base:** Ghidra `SC-LIVE` string/function maps (`reports-route-ghidra.txt`: 24 ENT_RPC funcs + 187 TRANSPORT funcs; `reports-servers-ghidra.txt`), 1,022 `sc.external.services.*` paths extracted from the LIVE binary, 22 service channels observed in the Oct 2 Nyx log, and live `Game.log` eCVS/gateway traces.  
**Companion to:** `ARCHITECTURE.md`, `SERVERS-STARTUP.md`, `LAUNCHER-STARTUP.md`, `NETWORK-CAPTURE.md`, `LOG-FEATURE-MAP.md`  
**Purpose:** Define the gRPC transport stack, service channel ordering, wire identifiers, authority split, and failure modes for OAM's client↔backend service communication.

---

## 1. Connection Establishment (First Seconds)

### 1.1 Launcher Hand-off

- **Out-of-band SSO:** No credentials on cmdline — no `LoginToken`/`username` flags in the binary
- **6 cmdline settings** (Launcher-Startup.md §1):
  1. `--grpc-client-endpoint-override`
  2. `--system-trace-env-id`
  3. `--envtag` (legacy; new `--system-startup-env-tag`)
  4. `--client-login-show-dialog=0`
  5. `--services-config-enabled`
  6. `--system-trace-s*`

### 1.2 gRPC Channel Order

Services are established in strict order:

1. **ConfigService** — repository/configuration service
2. **AnalyticsService** — telemetry/event submission service
3. **PushService** — push notification delivery
4. **PresenceService** — online/friend presence
5. **TraceService** — distributed tracing context
6. **Optional channels** (session-dependent)

Each channel follows the same gRPC/HTTP2 + protobuf wire format but with dedicated method surfaces.

---

## 2. Transport Stack (Three Layers)

### 2.1 Layer 1: gRPC/HTTP2 + protobuf

- **Protocol:** gRPC over HTTP/2
- **Messaging format:** protobuf (service-specific definitions)
- **CreateRpc:** Unary RPC — client sends request, server responds once
- **CreateServerStream:** Server-streaming RPC — server sends multiple messages in response
- **CreateBidirectionalStream:** Bidirectional streaming — both client and server send multiple messages

### 2.2 Fixed gRPC Tuning Strings

| Parameter | Value | Description |
|----------|----------|----------|
| `grpc.client.endpoint.override` | Custom endpoint override | Override default endpoint resolution |
| `keepalive` | 120s | Keepalive timeout for idle connections |
| `recv buffer` | 16 MB | Receive buffer limit |
| `send buffer` | 4 MB | Send buffer limit |

### 2.3 Three-Layer Transport Stack (Normative)

This is **not** a single-layer transport. The three layers must all be present:

| Layer | Protocol | Key Functions |
|----------|----------|----------|
| **Layer 1** | gRPC/HTTP2 + protobuf | CreateRpc, CreateServerStream, CreateBidirectionalStream |
| **Layer 2** | Service channels | ConfigService → AnalyticsService → PushService → PresenceService → TraceService |
| **Layer 3** | Wire identifiers | ENT_RPC funcs (24) + TRANSPORT funcs (187) from Ghidra analysis |

### 2.4 Service Channel Details

| Service | Purpose | Method Types |
|----------|----------|----------|
| **ConfigService** | Repository/configuration data | Unary RPCs |
| **AnalyticsService** | Telemetry/event submission | Unary RPCs |
| **PushService** | Push notification delivery | Possibly bidi or server-streaming |
| **PresenceService** | Online/friend presence | Unary RPCs |
| **TraceService** | Distributed tracing context | Unary RPCs |

---

## 3. Authority Split

### 3.1 Client Authority

- Client initiates all connections
- Client provides SSO token (out-of-band, no cmdline credentials)
- Client respects `--grpc-client-endpoint-override` if specified

### 3.2 Server Authority

- Servers accept connections on configured endpoints
- Serves method surfaces per service channel
- Handles authentication via SSO, not cmdline credentials

### 3.3 Authority Boundary

- **Client→gRPC channel:** SSO-validated, config-service-endpoint-resolved
- **Server↔gRPC:** Internal CIG infrastructure, no client-facing auth details exposed
- **Session lifecycle:** Launcher hands off → gRPC channels establish → services available

---

## 4. Wire Identifiers

### 4.1 ENT_RPC Functions (24 surveyed)

- Extracted from Ghidra `SC-LIVE` project, `reports-route-ghidra.txt`
- Fixed method dispatch identifiers for gRPC unary calls
- Each corresponds to a specific backend service+method combination

### 4.2 TRANSPORT Functions (187 surveyed)

- Extracted from Ghidra `SC-LIVE` project, `reports-route-ghidra.txt`
- Lower-level transport control, connection management, session lifecycle
- Include: connection open/close, keepalive, flow control, error propagation

### 4.3 gRPC Path Format

```
sc.external.services.{ServiceName}.{MethodName}
```

Examples from the 1,022 extracted paths:
- `sc.external.services.config.GetConfig`
- `sc.external.services.analytics.EmitEvent`
- `sc.external.services.push.SendPush`
- `sc.external.services.presence.GetPresence`
- `sc.external.services.trace.StartSpan`

---

## 5. Failure Modes

### 5.1 Connection Failures

| Failure | Cause | Recovery |
|----------|----------|----------|
| **Channel timeout** | gRPC connection not established within timeout | Retry with exponential backoff |
| **Endpoint unavailable** | `--grpc-client-endpoint-override` misconfigured | Fall back to default endpoint resolution |
| **SSO invalid** | Out-of-band SSO token expired or malformed | Re-authenticate via launcher |

### 5.2 Service Failures

| Failure | Cause | Recovery |
|----------|----------|----------|
| **Method not found** | Wire identifier mismatch | Verify ENT_RPC func mapping |
| **Protobuf serialization error** | Field type mismatch | Check protobuf definitions |
| **Stream cancellation** | Server-side error or connection loss | Handle gracefully, retry if idempotent |

### 5.3 Gateway/cVS Failures

- Live `Game.log` eCVS/gateway traces show failure propagation
- Failed gateway requests produce structured error entries in logs
- OAM should capture and surface gateway errors for debugging

---

## 6. Compliance & Conformance

### 6.1 MUST Conformance

- Establish gRPC channels in strict order: ConfigService → AnalyticsService → PushService → PresenceService → TraceService
- Use gRPC/HTTP2 + protobuf as the transport protocol
- Follow the three-layer transport stack (gRPC + service channels + wire identifiers)
- Use wire identifiers from Ghidra-surveyed ENT_RPC (24) + TRANSPORT (187) funcs
- Respect fixed gRPC tuning strings (keepalive 120s, 16 MB recv / 4 MB send limits)
- No credentials on cmdline — SSO only via out-of-band hand-off

### 6.2 SHOULD Conformance

- Tune gRPC buffers to match the 16 MB recv / 4 MB send limits
- Surface gateway/cVS failures from `Game.log` traces for debugging
- Implement channel timeout with exponential backoff retry

### 6.3 MAY Conformance

- Add optional additional service channels beyond the 5 surveyed
- Support bidirectional streaming for real-time data pipelines
- Extend wire identifier mapping for future service additions

---

## 7. Acceptance Criteria

- ✅ gRPC channels established in correct order (Config → Analytics → Push → Presence → Trace)
- ✅ Three-layer transport stack verified: gRPC/HTTP2 + protobuf + service channels + wire identifiers
- ✅ Fixed gRPC tuning strings respected (keepalive 120s, 16 MB recv / 4 MB send limits)
- ✅ Wire identifiers match Ghidra-surveyed ENT_RPC (24) + TRANSPORT (187) functions
- ✅ No cmdline credentials; SSO only via out-of-band hand-off
- ✅ Channel establishment failure modes captured and recoverable
- ✅ 1,022 `sc.external.services.*` paths surveyed and mapped
- ✅ 22 service channels observed in Nyx log evidence