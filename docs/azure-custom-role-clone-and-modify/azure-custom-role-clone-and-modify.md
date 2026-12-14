# Azure 角色的克隆与修改：基于 Contributor 创建自定义角色 Executor

这次实验的目标是让运维人员可以创建、修改和删除 Azure 资源，同时限制他们查看订阅费用和账单。以创建虚拟机为例，除了计算资源，还可能用到网络、存储和部署权限。与其逐项列出这些操作，我从内置的 Contributor 开始克隆，在 Azure 门户中创建了自定义角色 **Executor**。

实验中，我把 `Executor` 的可分配范围设为一个**管理组**，这样就可以在它下面的多个订阅中复用同一份角色定义。

## 目录

- [一、为什么使用克隆](#一为什么使用克隆)
- [二、Executor 的权限范围](#二executor-的权限范围)
- [三、操作前的准备](#三操作前的准备)
- [四、克隆 Contributor 并配置 Executor](#四克隆-contributor-并配置-executor)
- [五、分配角色并验证权限](#五分配角色并验证权限)

---

## 一、为什么使用克隆

Azure 角色定义的是一组允许执行的操作，例如读取资源、创建资源、删除资源或分配角色。内置角色覆盖了常见工作，但实际需求经常是“保留大部分能力，再增加或排除几项权限”。

例如：

| 实际需求 | 可考虑的起点 |
|---|---|
| 保留资源管理能力，但限制费用访问 | Contributor |
| 主要查看资源，再补充少量运维操作 | Reader 或对应服务的专用角色 |
| 管理某个服务，但排除其中的指定操作 | 对应服务的内置管理角色 |

克隆会生成一个**独立的自定义角色**，不会修改原来的内置角色，也不会复制原角色的用户分配关系。创建完成后，管理员需要另外把新角色分配给用户、组或应用。

克隆后的角色不会自动同步 Contributor 的后续修改。不过，如果保留 `actions` 中的 `"*"`，Azure 以后新增的管理操作也可能落入授权范围。因此要定期对照[内置角色定义](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/privileged#contributor)检查差异。

---

## 二、Executor 的权限范围

实验配置使用 `actions: ["*"]`，再用 `notActions` 排除 15 项操作或操作集合。`dataActions` 和 `notDataActions` 都为空，角色本身没有直接授予数据平面权限。

| 排除项 | 涉及的操作 |
|---|---|
| `Microsoft.Authorization` 下的 9 项 | 角色分配和角色定义的写入与删除、角色分配及资格计划请求、角色管理策略及其分配、提升访问权限 |
| `Microsoft.Blueprint` 下的 2 项 | 创建、更新和删除蓝图分配 |
| `Microsoft.Billing/*`、`Microsoft.Consumption/*`、`Microsoft.CostManagement/*`、`Microsoft.Commerce/*` | 这四个资源提供程序下的管理操作，包括读取费用和用量、管理预算和成本导出 |

---

## 三、操作前的准备

1. 在 Azure 门户的 **Management groups（管理组）** 中找到目标管理组，记下 **Management group ID**。填写 JSON 时用这个 ID，显示名称和订阅 ID 都不能代替它。
2. 确认管理员在目标管理组拥有 `Microsoft.Authorization/roleDefinitions/write` 权限。后续分配角色还需要在实际授权范围拥有 `Microsoft.Authorization/roleAssignments/write` 权限。只有 MCA 计费账户的 Owner 权限并不足以完成这两步。
3. 在管理组下选一个测试订阅，准备一个测试账号。先检查账号直接获得、通过组获得和从上级继承的角色，方便判断哪些权限来自 `Executor`。

---

## 四、克隆 Contributor 并配置 Executor

### 1. 从管理组进入角色列表

1. 登录 [Azure 门户](https://portal.azure.com)，打开 **Management groups（管理组）**，选择目标管理组。
2. 进入 **Access control (IAM)（访问控制）**，打开 **Roles（角色）**，搜索 `Contributor`。
3. 在 Contributor 行右侧选择 **… → Clone（克隆）**。

![Azure 门户 Roles 列表中的 Clone 入口，操作时选择 Contributor](./clone-menu.png)

### 2. 填写基本信息

在 **Basics（基本信息）** 中填写以下内容。角色名称在同一 Microsoft Entra 租户内需要唯一。

| 字段 | 实验配置 |
|---|---|
| Custom role name | `Executor` |
| Description | `Grant access to use all the resources` |
| Baseline permissions | 选择 **Clone a role**，源角色为 **Contributor** |

![微软官方示例中的 Basics 页面，实验使用上表中的名称和描述](./basics-values.png)

### 3. 检查克隆得到的权限

在 **Permissions（权限）** 中检查 Contributor 的原始权限，尤其是已排除的操作。后面编辑 JSON 时，可以据此确认哪些限制发生了变化。

![微软官方示例中的 Permissions 页面](./permissions.png)

要排除单个操作，可以点击 **Exclude permissions（排除权限）**，搜索并勾选对应操作。实验用到的 `Microsoft.Billing/*` 等通配符可以在 **JSON** 选项卡里直接填写。

![在 Exclude permissions 中选择要排除的操作](./exclude-permissions-select.png)

### 4. 将可分配范围设为管理组

打开 **Assignable scopes（可分配范围）**。如果列表中已有目标管理组，直接核对即可。否则点击 **Add assignable scopes**，选择目标管理组。实验只保留下图这一行，**Type** 为 **Management group**。

![Executor 的 Assignable scopes 只有一个管理组，路径末尾的管理组 ID 已遮盖](./executor-assignable-scopes.png)

[可分配范围](https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles#custom-role-limits)决定哪些地方可以选用这个角色。一个自定义角色的 `assignableScopes` 最多可以列出一个管理组。保存这项配置后，还要单独为用户或组分配角色。

### 5. 在 JSON 中核对实验配置

打开 **JSON → Edit（编辑）**。下面是实验中使用的[完整角色定义](./contributor-without-billing.portal.json)，管理组 ID 已替换为 `<management-group-id>`。复现时，保留 `/providers/Microsoft.Management/managementGroups/` 前缀，把占位符连同尖括号替换为第三节记下的管理组 ID。

```json
{
  "properties": {
    "roleName": "Executor",
    "description": "Grant access to use all the resources",
    "assignableScopes": [
      "/providers/Microsoft.Management/managementGroups/<management-group-id>"
    ],
    "permissions": [
      {
        "actions": [
          "*"
        ],
        "notActions": [
          "Microsoft.Authorization/roleAssignments/write",
          "Microsoft.Authorization/roleAssignments/delete",
          "Microsoft.Authorization/roleDefinitions/write",
          "Microsoft.Authorization/roleDefinitions/delete",
          "Microsoft.Authorization/roleAssignmentScheduleRequests/*",
          "Microsoft.Authorization/roleEligibilityScheduleRequests/*",
          "Microsoft.Authorization/roleManagementPolicies/*",
          "Microsoft.Authorization/roleManagementPolicyAssignments/*",
          "Microsoft.Authorization/elevateAccess/action",
          "Microsoft.Blueprint/blueprintAssignments/write",
          "Microsoft.Blueprint/blueprintAssignments/delete",
          "Microsoft.Billing/*",
          "Microsoft.Consumption/*",
          "Microsoft.CostManagement/*",
          "Microsoft.Commerce/*"
        ],
        "dataActions": [],
        "notDataActions": []
      }
    ]
  }
}
```

保存 JSON 后，回到 **Permissions** 和 **Assignable scopes**，核对排除项和管理组路径。

![微软官方示例中的 JSON 编辑入口](./json.png)

### 6. 创建或更新角色

首次创建时，选择 **Review + create（查看 + 创建）**，确认角色名称、权限和范围后点击 **Create（创建）**。如果列表中已有 `Executor`，从 **Roles → Executor → … → Edit** 打开角色编辑器。第 4 步的实验截图来自编辑已有角色的页面，所以最后一个选项卡显示 **Review + update**。

![微软官方示例中的 Review + create 页面](./review-create.png)

门户操作可参考微软的[创建或更新 Azure 自定义角色](https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles-portal)。

---

## 五、分配角色并验证权限

假设管理组下有订阅 A 和订阅 B，运维人员只负责订阅 A。此时可以在订阅 A 的 **Access control (IAM) → Add → Add role assignment** 中选择 `Executor`，将它分配给测试账号。这样，订阅 B 不会从这次分配中获得授权。如果把角色直接分配在管理组上，[下级订阅也会继承这次分配](https://learn.microsoft.com/en-us/azure/role-based-access-control/scope-overview)。

用测试账号登录 Azure 门户，按下表验证。下表列出的是验收目标，截图仅展示角色的可分配范围。

| 验证项 | 操作与预期 |
|---|---|
| 资源管理 | 在订阅 A 的测试资源组内创建测试资源、修改标签并删除，确认日常操作可以完成。 |
| 角色管理 | 在订阅 A 的 IAM 中查看账号的有效权限，确认没有写入角色分配或修改角色定义的权限。 |
| 费用与用量 | 在订阅 A 打开 **Cost Management → Cost analysis**，核对能否读取实际金额和用量明细。选择已有费用的时间段，避免把没有数据误判为没有权限。 |
| 账单与发票 | 如果使用 MCA，另行检查测试账号在计费账户、Billing Profile 和 Invoice Section 上的角色，确认是否仍可访问账单或发票。 |

如果账号仍能看到费用，先检查它是否还保留了 Contributor 或其他可以读取费用的角色。[Azure RBAC 的 `notActions`](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions#notactions) 只从当前角色中减去操作，其他角色授予的权限仍然有效。还要核对[计费范围的授权和费用可见性设置](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/assign-access-acm-data)。
