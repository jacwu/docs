# Azure Marketplace SaaS 订阅履约与发布指南

Azure Marketplace 是微软面向 Azure 用户的在线软件市场。企业可以在 Azure Portal 里搜索不同厂商提供的软件和云服务，比较功能、套餐和价格。除了虚拟机镜像、容器等可以部署到 Azure 的产品，企业也能在这里购买由软件厂商托管的 SaaS 服务。

[上架 Azure Marketplace](https://learn.microsoft.com/en-us/partner-center/marketplace/overview) 后，SaaS 厂商就多了一个接触企业客户的渠道。客户在 Azure Portal 里挑选同类软件时，就有机会看到这款产品。即使客户早已通过厂商官网试用过产品，Marketplace 也能帮他们省去一些采购手续。

以团队协作软件为例。研发团队试用后决定升级到标准版，接下来要由采购部门下单。如果企业已经与 Microsoft 签有采购协议，而厂商也选择了通过 Microsoft 销售（**Sell through Microsoft**），采购人员就可以沿用现有的采购流程，在 Azure Portal 选择套餐和席位数，用企业的 Azure 订阅结算。

订单在 Azure Portal 里完成，研发团队用的却还是厂商网站上原来的工作区。采购人员买下的席位，怎样才能用到这个工作区里？

对于需要厂商激活的套餐，买家下单后点击 **Configure account**，浏览器会带着购买凭证跳转到厂商的配置页（Landing page）。厂商的后端凭此查到客户买了哪档套餐、多少个席位。买家选定研发团队的工作区后，厂商就可以为它开通标准版，再通知 Microsoft 激活订阅。

从确认订单、关联客户账号到开通服务，这个过程称为 **SaaS 订阅履约**。此后，客户在 Azure Portal 增购席位、更换套餐或退订，厂商也要及时调整工作区的权限。要让两边的记录保持一致，就需要在产品中接入 Microsoft 提供的 SaaS Fulfillment API。

## 目录

- [一、在 Partner Center 配置商品和履约应用](#一在-partner-center-配置商品和履约应用)
- [二、从购买到激活订阅](#二从购买到激活订阅)
- [三、客户增购席位后，产品如何同步](#三客户增购席位后产品如何同步)
- [四、用预览买家账号做真实测试](#四用预览买家账号做真实测试)
- [五、确认预览结果并正式上架](#五确认预览结果并正式上架)
- [六、常见问题排查](#六常见问题排查)

---

## 一、在 Partner Center 配置商品和履约应用

### 1.1 创建商品和套餐

在 Partner Center 加入 Microsoft Marketplace 计划，填好收款所需的税务和付款资料。进入 **Marketplace offers → New offer → Software as a service**，[创建 SaaS Offer](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/create-new-saas-offer)，在 **Offer setup** 选择 **Sell through Microsoft**。

以一款按席位收费的团队协作软件为例。它在 Marketplace 上对应一个商品（**Offer**），商品下有标准版和专业版两个套餐（**Plan**）。假设一家企业为研发团队购买了 5 个标准版席位，后端查询这笔订阅时，就会看到下面三个字段。

| 字段 | 示例值 | 含义 |
| --- | --- | --- |
| `offerId` | `example-saas` | 买的是哪款产品 |
| `planId` | `standard-monthly` | 选的是哪档套餐 |
| `quantity` | `5` | 购买的席位数，适用于按席位计价的套餐 |

在 **Properties** 和 **Offer listing** 中填写产品介绍、条款、隐私和支持信息。在 [Plan overview](https://learn.microsoft.com/en-us/partner-center/marketplace/create-new-saas-offer-plans) 中设置价格、合同期限、付款频率、销售市场和可见范围。合同期限和付款频率可以不同，例如签一年合同，按月付款。

### 1.2 为什么要注册履约应用

客户登录后，你的产品知道了谁在操作。但当后端向 Marketplace 查询订单时，Microsoft 还需要知道，这个请求来自哪家软件发布者？它有权处理这款商品的订阅吗？

为此，发布者需要在自己的 Microsoft Entra 租户中[注册一个应用](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-registration)。这就是**履约应用**。在 Partner Center 里把它与商品关联后，你的后端就可以用它的身份申请访问令牌，调用 SaaS Fulfillment API 查询订单、激活订阅和处理变更。

处理订单的代码可以直接写在现有的 SaaS 后端，无需为此另建一个网站。买家登录要支持来自不同组织的用户，专门调用履约 API 的服务端应用则可以按 Microsoft 的建议注册为单租户应用。

1. 在发布者租户中打开 **Microsoft Entra ID → App registrations → New registration**。注册后，在概述页记下 **Directory (tenant) ID** 和 **Application (client) ID**。
2. 在 **Certificates & secrets** 创建应用凭据。如果使用客户端密钥，把密钥的值保存在服务端，后面申请令牌时会用到。
3. 按[注册说明](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-registration#register-a-microsoft-entra-id-secured-app)在同一租户中添加 Marketplace SaaS API 的服务主体。它代表 Microsoft 提供的 API，第一步注册的应用则代表调用这个 API 的发布者。

### 1.3 配置买家入口和 Webhook

回到 Offer 的 [Technical configuration](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/create-new-saas-offer-technical) 页面。这里要填两条公网可访问的 HTTPS 地址，以及刚才记下的两个 ID。

| 字段 | 示例或取值 |
| --- | --- |
| **Landing page URL** | `https://saas.example.com/marketplace/setup`。买家点击配置按钮后，浏览器会打开这个地址。购买凭证由 Microsoft 在跳转时附加。 |
| **Connection webhook** | `https://saas.example.com/api/marketplace/webhook`。Microsoft 向这里发送 `POST` 请求。若经过网关，需保留 `Authorization` 请求头。 |
| **Microsoft Entra tenant ID** | 发布者租户的 **Directory (tenant) ID**。 |
| **Microsoft Entra application ID** | 后端用来申请履约 API 令牌的 **Application (client) ID**。 |

如果想看买家配置页和发布者后台各自怎样实现，可以参考 [SaaS Accelerator](https://github.com/Azure/Commercial-Marketplace-SaaS-Accelerator) 的 CustomerSite 和 AdminSite。

---

## 二、从购买到激活订阅

### 2.1 买家点击 Configure account 后，浏览器去了哪里

买家在 [Azure Portal](https://learn.microsoft.com/en-us/marketplace/purchase-saas-offer-in-azure-portal) 选择用于结算的 Azure 订阅，选中标准版，填写 5 个席位，核对价格和期限后点击 **Complete purchase**。

以需要发布者激活的套餐为例，订单此时处于 `PendingFulfillmentStart`，即已购买、待开通。如果买家在这里关掉浏览器，你的网站还没有收到配置请求。买家可以稍后从购买通知邮件中点击 **Configure now**，继续配置。

如果买家直接点击 **Configure account** 或 **Configure account now**，Microsoft 会让浏览器向前面填写的 Landing page 发起一次 `GET` 请求。地址栏里会多出一个 `token` 参数。

```text
https://saas.example.com/marketplace/setup?token=example%2Bpurchase%2Freference
```

这里的 `token` 是 Marketplace 传来的购买凭证。套餐、席位数和购买人信息都要由后端拿这个凭证去查。对于这类订单，首次配置从[买家的浏览器跳转](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-life-cycle#purchased-but-not-yet-activated-pendingfulfillmentstart)开始，后端无需等待 Webhook 通知才去查单。

### 2.2 Landing page 上要做什么

Landing page 是客户把 Marketplace 订阅关联到产品账号的地方。假设客户已经有“研发”和“销售”两个工作区，页面可以显示“标准版，5 个席位”，让客户选择要升级的工作区。如果客户第一次使用产品，就在这里引导他创建工作区。

要让这个选择生效，后端需要先查到订阅，再核实当前用户是否有权配置它。可以在收到请求时调用 **Resolve**，把返回的订阅 ID 存入短期会话。这样，即使浏览器中途跳到 Microsoft 登录页，登录回来后也知道该继续处理哪笔订单。原始购买凭证应在访问日志中隐藏，也不要把它继续拼进登录跳转地址。

买家通过 [Microsoft 单点登录](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-life-cycle) 后，应用还要检查他在目标工作区的权限。能代表公司购买软件的人，未必有权修改公司所有工作区的配置。

### 2.3 向 Microsoft Entra ID 申请发布者令牌

Resolve 请求要带两份凭证。浏览器带来的 `token` 用于找到这笔订单，后端另行申请的 `access_token` 用于证明调用方的发布者身份。

后端用第 1.2 节注册的应用发起 [OAuth 2.0 客户端凭据请求](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-registration#how-to-get-the-publishers-authorization-token)，表单字段按 URL 编码。

```http
POST https://login.microsoftonline.com/{publisherTenantId}/oauth2/v2.0/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&client_id={clientId}&client_secret={urlEncodedClientSecret}&scope=20e940b3-4c77-4b0b-9a53-9e16a1b010a7%2F.default
```

这里的 `scope` 解码后是 `20e940b3-4c77-4b0b-9a53-9e16a1b010a7/.default`。其中的 GUID 是 Marketplace SaaS API 的固定应用 ID。你自己注册的应用 ID 填在 `client_id` 里。

后端从响应中取出 `access_token`，按 `expires_in` 缓存，在有效期内可以复用。客户端密钥和访问令牌都留在服务端。

### 2.4 用 Resolve 查询订阅

把发布者令牌放进 `Authorization`，把购买凭证放进 `x-ms-marketplace-token`。第 2.1 节网址中的 `%2B` 和 `%2F` 解码后分别是 `+` 和 `/`。如果 Web 框架已经解码了查询参数，直接使用解析结果即可。再次解码可能会把 `+` 变成空格。

```http
POST https://marketplaceapi.microsoft.com/api/saas/subscriptions/resolve?api-version=2018-08-31
Authorization: Bearer {publisherAccessToken}
Content-Type: application/json
x-ms-marketplace-token: example+purchase/reference
```

[Resolve](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-subscription-api#resolve-a-purchased-subscription) 成功时返回 HTTP `200`。下面是简化后的示例响应。

```json
{
  "id": "11111111-2222-4333-8444-555555555555",
  "subscriptionName": "Example workspace",
  "offerId": "example-saas",
  "planId": "standard-monthly",
  "quantity": 5,
  "subscription": {
    "saasSubscriptionStatus": "PendingFulfillmentStart",
    "purchaser": {
      "tenantId": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
      "objectId": "11111111-1111-4111-8111-111111111111"
    },
    "beneficiary": {
      "tenantId": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
      "objectId": "22222222-2222-4222-8222-222222222222"
    },
    "allowedCustomerOperations": ["Read", "Update", "Delete"]
  }
}
```

从 `offerId`、`planId` 和 `quantity` 可以看出，客户买的是标准版的 5 个席位。后端还要留意两处细节。

- `purchaser` 是购买人，`beneficiary` 是受益人。示例里两人的 `tenantId` 相同，`objectId` 不同。要结合登录身份、`allowedCustomerOperations` 和工作区权限判断当前用户能做什么。
- 顶层的 `id` 唯一标识这笔订阅。客户选定“研发”工作区后，把这个 ID 和工作区关联起来。客户再次打开配置页时，先查已有记录，避免重复开通席位。

购买凭证有效期为 24 小时。Resolve 返回 `400` 时，先查参数有没有丢失或被重复解码。如果凭证已经过期，让买家从 Marketplace 重新进入配置页即可，无需重新购买。

### 2.5 开通席位并调用 Activate

客户选定“研发”工作区后，产品先为它启用标准版功能，把席位上限设为 5。等客户实际可以使用服务，再调用 [Activate](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-subscription-api#activate-a-subscription) 通知 Microsoft。请求路径中的 `{marketplaceSubscriptionId}` 取自 Resolve 返回的 `id`。

```http
POST https://marketplaceapi.microsoft.com/api/saas/subscriptions/{marketplaceSubscriptionId}/activate?api-version=2018-08-31
Authorization: Bearer {publisherAccessToken}
Content-Type: application/json

{"planId": "standard-monthly"}
```

Activate 返回 HTTP `200` 表示 Microsoft 已收到请求，响应没有正文。配置页此时可以显示“正在确认订阅”。稍后由后台调用 [Get Subscription](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-subscription-api#get-subscription)，查询同一笔订阅。

```http
GET https://marketplaceapi.microsoft.com/api/saas/subscriptions/{marketplaceSubscriptionId}?api-version=2018-08-31
Authorization: Bearer {publisherAccessToken}
Content-Type: application/json
```

当 `saasSubscriptionStatus` 变为 `Subscribed`，就可以在配置页显示“已为研发工作区开通标准版，共 5 个席位”。如果状态暂时没变，让后台继续查询并更新本地记录，避免让客户反复点击开通按钮。

购买凭证过期后可以重新获取，但订单本身也有开通期限。订阅若在 `PendingFulfillmentStart` 状态下超过 [30 天](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-life-cycle#purchased-but-not-yet-activated-pendingfulfillmentstart)仍未激活，订单会作废。常规付费套餐从成功激活时开始计费。

### 2.6 哪些情况下可以跳过 Activate

已开通的客户从 Azure Portal 点击 **Manage account**，也可能带着购买凭证回到同一个 Landing page。Resolve 查到 `Subscribed` 后，核实用户权限，直接打开对应工作区的管理页即可。

对于启用了[自动激活](https://learn.microsoft.com/en-us/partner-center/marketplace/create-new-saas-offer-plans)且立即生效的套餐，Microsoft 会在购买时激活订阅，并向发布者发送 `Subscribe` Webhook。此时后端要根据通知开通服务，不能等买家访问配置页才开始处理。

---

## 三、客户增购席位后，产品如何同步

### 3.1 从 5 个席位增加到 8 个

几周后，研发团队又来了 3 位同事。管理员可以在 Azure Portal 里增购席位，也可能直接在你的产品里修改数量。两种操作的结果都是 8 个席位，调用 API 的顺序却不同。

**从 Azure Portal 增购**时，Microsoft 向你配置的 Webhook 发送 `ChangeQuantity` 通知。后端核实这次变更，确认产品能支持 8 个席位，然后向 Microsoft 回报处理结果。通知中的 `quantity` 是变更后的总数，所以应把上限设为 8。即使同一条通知送达两次，席位数也不会多加一次。

**从产品内增购**时，由你的后端调用 [订阅变更 API](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-subscription-api)，向 `PATCH /saas/subscriptions/{id}` 提交 `{"quantity": 8}`。收到 HTTP `202` 后，按响应头里的 `Operation-Location` 查询处理进度。操作成功后，再把工作区的席位上限更新为 8。

本节的 Fulfillment API 路径省略了公共前缀 `https://marketplaceapi.microsoft.com/api` 和查询参数 `?api-version=2018-08-31`。Microsoft 文档中的 v2 指 API 系列，请求仍使用这个日期版本。

### 3.2 Webhook 收到通知后，如何回报结果

以 `ChangeQuantity` 为例，Webhook 返回的 HTTP `200` 只表示收到了通知。发布者还要通过 [Operations API](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-operations-api) 告诉 Microsoft 能否接受这次变更。

1. 验证请求头中 Bearer JWT 的签名和有效期。将 `aud`、`tid` 分别与履约应用的 Client ID、Tenant ID 核对，并检查发送方声明 `appid` 或 `azp`。
2. 从通知里取出订阅 ID 和操作 ID，调用 `GET /saas/subscriptions/{id}/operations/{operationId}` 核实操作内容。按这两个 ID 记录处理进度，重复收到同一操作时复用已有结果。
3. 确认可以完成变更后，向 `PATCH /saas/subscriptions/{id}/operations/{operationId}` 提交 `{"status": "Success"}`。无法接受变更时，提交 `{"status": "Failure"}`。

**收到换套餐或改席位的通知后，发布者要在 10 秒内答复。** 按 Microsoft 的 [Webhook 处理规则](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-webhook)，如果发布者没有及时答复，Microsoft 会自动接受 `ChangePlan` 和 `ChangeQuantity` 请求。例如，客户想从 8 个席位减到 5 个，产品里却有 7 人在用。如果产品要求先移除多余的成员，后端就要在这 10 秒内拒绝变更。

`Suspend`、`Reinstate`、`Renew` 和 `Unsubscribe` 等通知则按各自的事件规则处理。核对订阅最新状态后，分别暂停或恢复访问、更新续订记录，或在退订生效时收回权限。如果客户从你的产品发起退订，后端用 `DELETE /saas/subscriptions/{id}` 提交请求。

### 3.3 订阅状态和产品记录不一致时，查哪个接口

客户明明增购了 3 个席位，产品里却还是 5 个。遇到这种情况，先查 Microsoft 记录的当前数量。如果已经是 8，检查本地工作区映射和更新记录。如果仍是 5，再用操作 ID 查这次增购是否成功。

为方便事后追查，可以把待确认的操作保存在数据库或持久队列中。即使服务中途重启，也能用保存的操作 ID 查到 Microsoft 的处理结果，再决定是否重试。

| 要查的内容 | 接口 |
| --- | --- |
| 当前套餐、席位和订阅状态 | `GET /saas/subscriptions/{id}`，查看 `planId`、`quantity` 和 `saasSubscriptionStatus` |
| 某次变更的结果 | `GET /saas/subscriptions/{id}/operations/{operationId}` |
| 这笔订阅还有哪些待处理操作 | `GET /saas/subscriptions/{id}/operations` |
| 客户可以切换到哪些套餐 | `GET /saas/subscriptions/{id}/listAvailablePlans` |
| 发布者名下的全部订阅 | `GET /saas/subscriptions`，沿 `@nextLink` 翻页 |

最后一个接口会返回同一发布者名下[多个商品的订阅](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/pc-saas-fulfillment-subscription-api#get-list-of-all-subscriptions)，包括已退订的记录。如果后台只管理一款产品，就要按 `offerId` 筛选。

如果产品还按 API 调用次数等用量收费，另需接入 [Marketplace Metering API](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/marketplace-metering-service-apis)。按订阅、计量维度和小时汇总需要计费的用量并去重，通过 `POST /api/usageEvent` 或 `POST /api/batchUsageEvent` 上报。上例中的 8 个席位已经由 Fulfillment API 记录，无需再作为用量上报。

---

## 四、用预览买家账号做真实测试

商品还没公开上架，测试人员怎么下单？在 Partner Center 里把他的登录邮箱加入 **Preview audience**。预览生成后，他就可以用这个账号从 Azure Portal 购买套餐。Microsoft 会签发真实的购买凭证，你可以拿这笔订阅验证前面写好的配置页和履约接口。

**通过预览链接购买付费套餐也会计费。** 提交订单前，先核对价格、合同期限、付款频率和自动续费设置。如需申请免扣费，请在购买前向 [Partner Center 支持](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/review-publish-offer#previewing-and-approving-your-offer)确认具体安排。详见 [Microsoft 的预览计费说明](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/test-publish-saas-offer#preview-and-test-your-offer)。

### 4.1 把测试账号加入 Preview audience

在 Partner Center 打开这款商品的 [Preview audience](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/create-new-saas-offer-preview)，填入测试人员实际登录时使用的 Microsoft Entra 账号或 Microsoft 个人账号邮箱，保存草稿。

加入名单后，这个账号就具备了购买预览商品的资格。能否用某个 Azure 订阅付款，还取决于该订阅的授权和组织的 Marketplace 购买策略。建议先用测试账号登录 Azure Portal，确认默认目录、可用订阅和资源组，并检查[购买和配置权限](https://learn.microsoft.com/en-us/marketplace/purchase-saas-offer-in-azure-portal)。

### 4.2 提交预览，找到购买链接

填写完 Offer 的必填项后，打开 **Review and publish**，在 **Notes for certification** 中写明产品入口、测试套餐、登录步骤和预期结果。若认证人员需要专用账号才能进入产品，通过认证渠道提供访问资料。

提交前，按 [SaaS 认证要求](https://learn.microsoft.com/en-us/legal/marketplace/certification-policies#1000-software-as-a-service-saas)检查工作或学校账号、Microsoft 个人账号的登录支持，以及首次激活时申请的 Microsoft Graph 权限。

点击 **Publish** 后，Partner Center 开始验证商品并生成预览。等 **Offer overview** 进入 **Publisher signoff** 阶段，在 **Go live** 附近查找预览链接，也可以查看 Microsoft 发来的预览通知邮件。根据商品的上架选项，页面可能提供 Microsoft Marketplace 或 Azure Portal 的预览链接。

**这时就可以开始测试，先不用点 Go live。** 如果只有 Marketplace 预览链接，就从该链接进入商品页，选择套餐后按提示继续购买。

### 4.3 用同一笔订单核对购买和开通结果

用加入 Preview audience 的账号打开[预览链接](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/test-saas-preview-offer)。以标准版为例，测试时可以逐项核对下面的结果。

| 操作 | 应该看到的结果 |
| --- | --- |
| 选择标准版和 5 个席位，核对费用后提交购买 | Azure Portal 显示购买结果，并提供 **Configure account** 入口 |
| 点击 **Configure account**，完成 Microsoft 登录 | 浏览器打开配置页，页面显示标准版和 5 个席位 |
| 选择“研发”工作区并确认开通 | 后端调用 Activate，随后查询同一笔订阅，状态变为 `Subscribed` |
| 重新登录产品，分别打开两个工作区 | “研发”可以使用标准版的 5 个席位，“销售”保留原来的权限 |
| 从 Azure Portal 再次点击 **Manage account** | 打开已关联的工作区，席位数仍为 5 |

如果产品支持换套餐、调整席位或退订，可以继续测试这些操作。每次变更都对照 Microsoft 的操作结果和产品里的实际权限。测试结束后按计划取消测试订阅或关闭续费，并核对计费状态。

---

## 五、确认预览结果并正式上架

回到 **Offer overview**，如果看到 **View validation report**，先逐项处理报告中的警告。若修改了价格、套餐或技术配置，重新提交后要用最新预览确认改动已经生效。

确认预览中的商品信息、购买流程和产品权限都符合预期后，再点击 **Go live**。在 [Offer overview](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/review-publish-offer) 跟进认证和发布进度。状态变成 **Live** 后，用正式商品链接检查商店详情、可售市场和套餐价格。

上线后，如果只修复配置页或 Webhook 的代码，按产品原有流程部署即可。如果改了商品介绍、售价或 Landing page URL，还要在 Partner Center [更新并重新发布 Offer](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/update-existing-offer)。

---

## 六、常见问题排查

排查时先找到 Resolve 返回的订阅 `id`。如果涉及换套餐或改席位，再找到对应的 `operationId`。同一笔订阅可以有多次变更，只看订阅状态 `Subscribed`，看不出某一次增购是否成功。

| 现象 | 从哪里查起 |
| --- | --- |
| 看不到预览链接 | 查看 **Offer overview** 是否已进入 **Publisher signoff**，再查预览通知邮件。 |
| 能看到商品，却无法下单 | 核对当前登录邮箱是否在 **Preview audience** 中，再检查目录、Azure 订阅权限和组织购买策略。 |
| 已经买到商品，点配置时 Azure Portal 返回 `403` | Azure Portal 需要 `Microsoft.SaaS/resources/listAccessToken/action` 才能获取配置链接。检查买家是否有[这项权限](https://learn.microsoft.com/en-us/marketplace/purchase-saas-offer-in-azure-portal)。 |
| 后端调用 Fulfillment API 返回 `401` 或 `403` | 检查令牌是否过期、`scope` 是否正确，再比对申请令牌和 Partner Center 所用的 Tenant ID、Client ID，确认已注册 SaaS API 服务主体。 |
| 买家点了确认，后台找不到开通记录 | 从 Landing page 的请求查起，依次核对 Resolve、登录回调、工作区授权和任务创建记录。 |
| 买家已确认，状态仍是 `PendingFulfillmentStart` | 查产品是否已开通，后台是否仍在等管理员审批，以及是否实际发出了 Activate 请求。 |
| 已经调用 Activate，门户仍显示待开通 | 用 Get Subscription 查同一笔订阅。如果已是 `Subscribed`，检查后台有没有把查询结果写回本地。 |
| 本地套餐列表为空 | 确认后台从哪里读取套餐。如果目录从购买记录生成，首次同步前可能为空。要查某笔订阅可切换的套餐，用 `listAvailablePlans`。 |
| 全量同步后出现其他产品的订阅 | 检查列表查询和管理操作是否都按 `offerId` 限定了产品范围。 |

为了方便核对，可以在服务端日志中同时记录订阅 ID、操作 ID 和 Microsoft API 返回的 `x-ms-correlationid`。这样即使客户只记得大致操作时间，也能从工作区找到订阅，再追查当时那次请求的结果。
