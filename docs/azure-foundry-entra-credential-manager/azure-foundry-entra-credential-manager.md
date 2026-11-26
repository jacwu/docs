# 使用 Microsoft Entra ID 跨租户调用 Azure Foundry

通过密码或 API Key 访问模型服务时，长期凭据容易分散在配置文件、开发者电脑、部署脚本和聊天记录中。一旦泄露，持有者就可能使用相应权限调用模型并产生费用。多个应用共用一把密钥时，单独撤销某个应用的访问和追踪调用来源也会变得困难，轮换密钥还需要协调所有使用方更新配置。

跨租户协作会进一步增加凭据分发和维护的成本。可以通过 Microsoft Entra ID 为应用获取短期访问令牌，再以 `Authorization: Bearer <access_token>` 调用 Azure Foundry，并通过 Azure RBAC 为应用分配资源级权限。引入 APIM 后，还可以集中管理后端应用凭据，减少它们在各个客户端中的分发。

本文先介绍应用自行获取 token 并调用模型的方法，再介绍如何让 **Azure API Management（APIM）的 Credential manager** 管理后端凭据和令牌，完成跨 Entra 租户的模型调用。

## 目录

- [一、身份、权限与调用链路](#一身份权限与调用链路)
- [二、创建应用身份并授予模型调用权限](#二创建应用身份并授予模型调用权限)
- [三、方法一自行获取 token 并调用 Foundry](#三方法一自行获取-token-并调用-foundry)
- [四、方法二使用 APIM Credential manager](#四方法二使用-apim-credential-manager)
- [五、令牌有效期与凭据维护](#五令牌有效期与凭据维护)

---

## 一、身份、权限与调用链路

本文使用两个 Entra 租户。

| 位置 | 部署内容 |
| --- | --- |
| 租户 A | APIM、Credential manager、APIM 系统分配托管身份 |
| 租户 B | Foundry、模型部署、用于访问模型的应用注册和服务主体 |

先在 B 创建应用，并给该应用的服务主体分配 Foundry 资源上的调用权限。随后，无论调用程序运行在本机、租户 A 的服务器还是 APIM 中，都可以使用这组 B 的应用凭据向 B 获取访问令牌。

```mermaid
sequenceDiagram
    participant C as 调用程序
    participant E as 租户 B 的 Entra ID
    participant F as 租户 B 的 Foundry
    C->>E: Client ID + Client Secret，请求模型访问令牌
    E-->>C: access_token + expires_in
    C->>F: Authorization Bearer 令牌 + 模型请求
    F->>F: 校验令牌与 Azure RBAC 权限
    F-->>C: 模型响应或 SSE 事件流
```

这里需要准备三类信息。

| 信息 | 用途 |
| --- | --- |
| Tenant ID、Client ID、Client Secret | 让应用向 Entra ID 获取 token |
| Foundry endpoint、模型部署名称 | 确定请求发往哪个资源、调用哪个部署 |
| Foundry 资源上的 Azure 角色分配 | 允许应用使用该资源中的模型 |

创建应用注册后，Entra 会在该租户中创建对应的服务主体。角色分配的成员选择这个服务主体，令牌请求中的 `client_id` 使用应用的 **Application (client) ID**。

---

## 二、创建应用身份并授予模型调用权限

### 2.1 在租户 B 注册应用

1. 登录 Azure Portal，切换到 **Foundry 所属的租户 B**。
2. 进入 **Microsoft Entra ID → App registrations → New registration**。
3. 名称填写 `foundry-model-client`。
4. 支持的账户类型选择 **Accounts in this organizational directory only**。
5. 完成创建，在 Overview 中记录 **Directory (tenant) ID** 和 **Application (client) ID**。

调用程序可以在其他租户运行，应用仍可采用上述单租户配置，因为本例向租户 B 的 token endpoint 申请令牌。

### 2.2 创建客户端密码

进入应用的 **Certificates & secrets → Client secrets → New client secret**，填写描述并选择有效期。创建后立即保存 **Value**，后续获取 token 时使用这个值。离开页面后，门户无法再次显示该密码值。

### 2.3 授予 Foundry 资源调用权限

打开目标 **Foundry / Azure OpenAI 资源 → Access control (IAM) → Add role assignment**。

- 角色选择 **Cognitive Services OpenAI User**。
- 成员类型选择 **User, group, or service principal**。
- 搜索并选择刚创建的 `foundry-model-client` 应用。
- 作用域使用当前 Foundry 资源，完成分配。

该角色包含通过 Entra ID 调用已部署 Azure OpenAI 模型的权限。新增角色分配可能需要几分钟传播。

---

## 三、方法一自行获取 token 并调用 Foundry

### 3.1 准备环境变量

以下示例使用 Bash、Python 3 标准库和 curl。将占位符替换为第二节准备的信息，在同一个终端中依次执行。

```bash
export TENANT_B_ID="<租户B的Tenant ID>"
export CLIENT_ID="<Application client ID>"
export FOUNDRY_ENDPOINT="https://<Foundry资源名称>.services.ai.azure.com"
```

`FOUNDRY_ENDPOINT` 使用资源级端点，后面会追加 `/openai/v1/chat/completions`。

### 3.2 向租户 B 获取 token

获取令牌的请求如下。请求体按 `application/x-www-form-urlencoded` 编码。

```text
POST https://login.microsoftonline.com/<租户B的Tenant ID>/oauth2/v2.0/token

grant_type=client_credentials
client_id=<Application client ID>
client_secret=<客户端密码的Value>
scope=https://cognitiveservices.azure.com/.default
```

可以用下面的代码执行该请求。运行时通过隐藏输入读取客户端密码，stdout 只输出 token，由 Bash 接收为 `ACCESS_TOKEN`。有效期提示输出到 stderr。

```bash
ACCESS_TOKEN="$(python3 - <<'PY'
import json
import os
import sys
from getpass import getpass
from urllib.parse import urlencode
from urllib.request import Request, urlopen

tenant_id = os.environ["TENANT_B_ID"]
client_id = os.environ["CLIENT_ID"]
client_secret = getpass("Client Secret Value（输入不回显） ")

form = urlencode({
    "grant_type": "client_credentials",
    "client_id": client_id,
    "client_secret": client_secret,
    "scope": "https://cognitiveservices.azure.com/.default",
}).encode("utf-8")

request = Request(
    f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token",
    data=form,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    method="POST",
)

with urlopen(request, timeout=60) as response:
    result = json.load(response)

print(f"本次令牌有效期为 {result['expires_in']} 秒。", file=sys.stderr)
print(result["access_token"])
PY
)" || exit 1
```

Entra 的成功响应通常包含以下字段，具体有效期以实际返回值为准。Client Credentials 流程在 token 到期后使用应用凭据重新申请访问令牌。

```json
{
  "token_type": "Bearer",
  "expires_in": 3599,
  "access_token": "eyJ..."
}
```

### 3.3 使用 curl 发起流式模型调用

```bash
printf 'Authorization: Bearer %s\n' "$ACCESS_TOKEN" |
  curl --fail-with-body --no-buffer \
    --connect-timeout 15 --max-time 180 \
    "${FOUNDRY_ENDPOINT}/openai/v1/chat/completions" \
    -H @- \
    -H "Content-Type: application/json" \
    -d '{
      "model": "gpt-5.6-sol",
      "messages": [
        {"role": "user", "content": "你好"}
      ],
      "stream": true
    }'
```

这里用 `-H @-` 从标准输入读取 Authorization 头，token 保存在当前 shell 变量中。`model` 填写 Foundry 中实际创建的**部署名称**。本例使用的 OAuth scope 为 `https://cognitiveservices.azure.com/.default`。

---

## 四、方法二使用 APIM Credential manager

### 4.1 让网关管理后端令牌

当多个客户端需要调用同一批模型时，可以把租户 B 的应用凭据保存在 APIM Credential manager 中。客户端只持有网关订阅密钥。

**向租户 B 的 Entra ID 申请 Foundry 访问令牌的流程由 Credential manager 负责。** APIM 网关执行策略向 Credential manager 请求有效令牌，再把返回的 token 写入 Authorization 请求头，实际调用 Foundry 模型。

```mermaid
flowchart LR
    C[客户端] -->|网关订阅密钥| A[租户 A 的 APIM]
    A -->|系统托管身份获准使用连接| CM[Credential manager]
    CM -->|租户 B 的应用凭据| E[租户 B 的 Entra ID]
    E -->|模型访问令牌| CM
    CM -->|供策略读取的 token| A
    A -->|Bearer token| F[租户 B 的 Foundry]
    F -->|SSE 事件流| A
    A -->|流式响应| C
```

这里有两份身份需要授权。

| 身份 | 授权位置与用途 |
| --- | --- |
| A 中的 APIM 系统分配托管身份 | Credential manager connection 的 Access policy，允许 APIM 使用该连接 |
| B 中的应用服务主体 | B 的 Foundry 资源 IAM，允许调用模型 |

本文采用支持 Credential manager 的传统 APIM 托管网关，在服务级配置连接和策略。Workspaces 当前不支持 Credential manager。各层级的 token 缓存差异见第五节。

### 4.2 启用 APIM 系统分配托管身份

在 Azure Portal 打开 APIM，进入 **Security → Managed identities → System assigned**，启用身份并保存。记录该身份的 **Object (principal) ID**，后续连接的 Access policy 要授予这个身份使用权限。

### 4.3 创建 Credential provider 和 connection

进入 **APIs → Credential manager → Create**，创建 Microsoft Entra provider。名称可以使用 `tenant-b-foundry`。

| 配置项 | 填写内容 |
| --- | --- |
| Identity provider | Azure Active Directory v1 |
| Grant type | Client credentials |
| Authorization URL / Login URI | `https://login.microsoftonline.com` |
| Tenant ID | **租户 B** 的 ID |
| Resource URL | `https://cognitiveservices.azure.com` |
| Client ID | B 中应用的 Application (client) ID |
| Client secret | B 中应用的客户端密码 Value |

在向导中创建名为 `foundry-model-client` 的 connection，填写应用凭据并保存，确认状态为 **Connected**。进入该连接的 **Access policy**，确认租户 A 的 APIM 系统分配托管身份被允许使用此连接。

门户向导可能把 provider 设置和 connection 设置分开展示。Client Credentials 的应用凭据归连接管理，后续更新客户端密码也在 connection 上操作。Microsoft Entra provider 使用 v1 endpoint，其 `Resource URL` 填资源受众；第三节 v2 token 请求使用带 `/.default` 的 `scope`。

### 4.4 创建对外 API 和调用订阅

在 APIM 中创建 HTTP API，并配置以下内容。

| 配置项 | 值 |
| --- | --- |
| Display name | `Foundry models` |
| Web service URL | `https://<Foundry资源名称>.services.ai.azure.com/openai/v1` |
| API URL suffix | `foundry/openai/v1` |
| Protocol | HTTPS |
| Subscription required | 启用 |

添加一个 operation，方法为 **POST**，URL 为 **`/chat/completions`**。

再到 **Subscriptions** 创建专用订阅，Scope 选择这个 API，确认状态为 **Active**，保存其 primary key 或 secondary key。客户端通过 `Ocp-Apim-Subscription-Key` 传入这把网关密钥。

### 4.5 配置 API Policy

在该 API 的策略编辑器中使用下面的完整策略。`provider-id` 和 `authorization-id` 分别填写 4.3 创建的 provider 与 connection 名称。

```xml
<policies>
  <inbound>
    <base />
    <get-authorization-context
      provider-id="tenant-b-foundry"
      authorization-id="foundry-model-client"
      context-variable-name="foundry-auth"
      identity-type="managed"
      ignore-error="false" />
    <set-header name="Authorization" exists-action="override">
      <value>@("Bearer " + ((Authorization)context.Variables["foundry-auth"]).AccessToken)</value>
    </set-header>
    <set-header name="api-key" exists-action="delete" />
    <set-header name="Ocp-Apim-Subscription-Key" exists-action="delete" />
    <set-query-parameter name="subscription-key" exists-action="delete" />
  </inbound>
  <backend>
    <forward-request timeout="180" buffer-response="false" />
  </backend>
  <outbound>
    <base />
  </outbound>
  <on-error>
    <base />
  </on-error>
</policies>
```

APIM 执行 `get-authorization-context` 时，Credential manager 根据 APIM 的系统托管身份检查连接的使用权限。需要获取新令牌时，Credential manager 使用连接中保存的 B 应用凭据，向 B 的 Entra ID 申请 token，并把有效令牌交给 APIM 策略。

随后，APIM 执行 `set-header`，用该 token 覆盖发往 Foundry 的 Authorization 头，再转发模型请求。APIM 完成前端订阅校验后，策略删除网关密钥头及默认查询参数，避免把客户端网关凭据带到 Foundry。

`buffer-response="false"` 用于收到后端块后及时转发。保持 outbound 中的响应正文透传，并检查继承策略和诊断配置，避免读取或记录完整响应正文而触发缓冲。

### 4.6 调用 APIM 验证

在 Bash 中执行，按提示输入网关订阅密钥。

```bash
APIM_ENDPOINT="https://<APIM名称>.azure-api.net"

read -r -s -p "APIM subscription key（输入不回显） " APIM_KEY
printf '\n'

printf 'Ocp-Apim-Subscription-Key: %s\n' "$APIM_KEY" |
  curl --fail-with-body --no-buffer \
    --connect-timeout 15 --max-time 180 \
    "${APIM_ENDPOINT}/foundry/openai/v1/chat/completions" \
    -H @- \
    -H "Content-Type: application/json" \
    -d '{
      "model": "gpt-5.6-sol",
      "messages": [
        {"role": "user", "content": "你好"}
      ],
      "stream": true
    }'
```

检查以下结果。

| 测试 | 预期 |
| --- | --- |
| 有效网关订阅密钥，正常模型请求 | HTTP 200，返回模型响应 |
| `stream: true` | SSE 事件和结束标记 `[DONE]` |
| 不携带网关订阅密钥 | HTTP 401 |

### 4.7 多个 Foundry 使用不同凭据

为不同应用创建独立 connection，并在策略中维护目标 Foundry 与 provider、connection 的映射。两项连接标识支持策略表达式，可以随选路结果确定。跨租户时，各 provider 分别配置相应租户的 Tenant ID。

原生后端池的成员选择与连接选择需要共同设计。采用 Credential manager 时，可以把共用凭据的 Foundry 组成一个池，或者由策略同时选择具体后端和对应 connection；切换凭据不同的后端时同步覆盖 Authorization。本文实测覆盖单个 Foundry 与单个 connection，多个凭据的选路需要另行验证。

---

## 五、令牌有效期与凭据维护

### 5.1 自行调用时谁处理到期

直接执行第三节的代码时，`ACCESS_TOKEN` 是当前 shell 中的一份令牌。到期后重新执行获取步骤。长期运行的服务可以使用 Azure Identity 的 `ClientSecretCredential` 配合 token provider，由 SDK 获取和复用有效令牌。

Client Credentials 使用应用凭据重新获取 token。`expires_in` 描述访问令牌的有效期，Client Secret 则遵循创建时设置的到期时间。

### 5.2 Credential manager 如何处理到期

通过 APIM 调用时，Credential manager 负责获取和重新获取后端令牌，客户端可以一直使用有效的网关订阅密钥。客户端密码到期前，需要在 B 创建新密码并更新 APIM connection 的凭据配置。

按微软文档，classic 和 v2 层级会在网关缓存访问令牌，缓存通常持续到 token 过期前约三分钟。**Consumption 层级不提供网关本地访问令牌缓存**，仍可通过 Credential manager 管理后端认证。
