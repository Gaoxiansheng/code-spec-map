import json
from pathlib import Path

CLASSDEFS = """    classDef newc fill:#e6f6ec,stroke:#17a45f,stroke-width:2px,color:#0b5c3a
    classDef oldc fill:#f1f3f6,stroke:#9aa3af,stroke-width:1.2px,stroke-dasharray:5 3,color:#5a6068
    classDef extc fill:#eaf1fe,stroke:#3574f0,stroke-width:1.6px,color:#1c3257
    classDef warnc fill:#fff4e0,stroke:#e6a23c,stroke-width:1.6px,color:#7a4101
    classDef errc fill:#fdecec,stroke:#e5484d,stroke-width:1.8px,color:#b3232a"""

OVER = f"""flowchart LR
{CLASSDEFS}

    subgraph ENTRY["① 入口层 · container"]
        direction TB
        APP["Ihr360RosterPluginProviderApplication<br/>main() · scanBasePackages 多包装配"]
        FILTER["MultiTenancySchemaFilter<br/>租户 schema 路由"]
        AUTH["BizAccessTokenInterceptor<br/>token 校验"]
        CTRL["EsignProcess2ndController<br/>apply() / applyInitiate() 两个入口"]
        PM["EsignProcessManager<br/>validateApplyParam · buildSignParamVO"]
    end
    subgraph DOMAIN["② 领域层 · project / web-api"]
        direction TB
        APPLY["EsignApplyManager<br/>handleBatchSend() · batchId · saveServiceOrder()"]
        TPL["EsignTemplateServiceImpl<br/>getDetail() · EsignTemplateDao"]
        CORP["EsignCorporationServiceImpl<br/>主体与印章 · getCompanySupplier"]
        EVT["EsignEventServiceImpl<br/>sendEsignSendMessage"]
    end
    subgraph ASYNC["③ 异步层 · project / daemon-api"]
        direction TB
        CONS["EsignSendConsumer<br/>onEvent · EsignSendInput"]
        SEND["EsignSendServiceImpl<br/>handleMsg · generateEsignRecord"]
        RENDER["WordFileGenerateConsumer / DynamicTemplateGenerateFileConsumer<br/>文件渲染消费者"]
        FACADE["InitiateSignParamFacade<br/>initiateSign() · SupplierHandlerFactory"]
    end
    subgraph EXT["④ 外部依赖 · Feign / SDK / DB"]
        direction TB
        STAFF["Ihr360StaffMiddleFeignClient<br/>员工与合同记录"]
        AUTHZ["AuthorizationCenterProviderFeignService<br/>主管理员"]
        PAY["CompanyAccountFeign / ServiceOrderFeign<br/>份额与订单"]
        WORD["Ihr360WordFeignClient<br/>文件渲染"]
        DB[("EsignRecordDao / EsignTemplateDao")]
        API["SignApiClient<br/>batchSignContract"]
        SUP[("电子签供应商<br/>法大大 / 契约锁")]
    end
    ERR["校验失败<br/>合同份额不足 / 模板禁用"]

    APP --> FILTER --> AUTH --> CTRL
    CTRL -->|"/v1/esign/apply"| PM
    CTRL -->|"digitalContracts/initiate"| PM
    PM --> TPL
    PM --> CORP
    PM --> APPLY
    PM -. 员工信息 .-> STAFF
    CTRL -. 业务流入口取主管理员 .-> AUTHZ
    APPLY --> PAY
    APPLY --> DB
    APPLY -. 邀请绑定 .-> STAFF
    APPLY -. 份额校验失败 .-> ERR
    APPLY --> EVT
    EVT -. Cloud Stream .-> CONS
    CONS --> SEND
    SEND --> RENDER
    SEND --> DB
    SEND -. 在线编辑渲染 .-> WORD
    RENDER --> FACADE
    FACADE --> API --> SUP

    class APP,FILTER,AUTH,CTRL,PM newc
    class APPLY,TPL,CORP oldc
    class EVT,CONS,SEND,RENDER,FACADE warnc
    class STAFF,AUTHZ,PAY,WORD,DB,API,SUP extc
    class ERR errc"""

SEQ = """sequenceDiagram
    autonumber
    participant CLIENT as 调用方<br/>2ndparty / 业务流引擎
    participant FILTER as MultiTenancySchemaFilter<br/>租户 schema
    participant AUTH as BizAccessTokenInterceptor<br/>token 校验
    participant CTRL as EsignProcess2ndController<br/>apply() / applyInitiate()
    participant PM as EsignProcessManager<br/>validateApplyParam / buildSignParamVO
    participant APPLY as EsignApplyManager<br/>handleBatchSend()
    participant TPL as EsignTemplateServiceImpl<br/>getDetail()
    participant PAY as CompanyAccountFeign / ServiceOrderFeign
    participant EVT as EsignEventServiceImpl<br/>sendEsignSendMessage
    participant CONS as EsignSendConsumer<br/>onEvent · EsignSendInput
    participant SEND as EsignSendServiceImpl<br/>handleMsg
    participant FACADE as InitiateSignParamFacade<br/>initiateSign()
    participant API as SignApiClient<br/>batchSignContract
    participant SUP as 电子签供应商

    Note over CLIENT,PM: 同步入口：参数校验与 SignParamVO 组装
    CLIENT->>FILTER: HTTP 请求，companyId 决定 schema
    FILTER->>AUTH: 透传并校验 token
    AUTH->>CTRL: 进入 controller
    CTRL->>PM: validateApplyParam()
    PM->>TPL: getDetail() 取模板与签署方
    TPL-->>PM: 模板详情（含签署方配置）
    PM-->>CTRL: 校验通过
    CTRL->>PM: buildSignParamVO()
    PM-->>CTRL: SignParamVO
    CTRL->>APPLY: handleBatchSend()
    Note over APPLY,PAY: 批处理：批次 / 扣费 / 事件
    APPLY->>PAY: saveServiceOrder() 校验份额
    alt 份额不足
        PAY-->>APPLY: 合同份额不足
        APPLY-->>CLIENT: Ihr360Exception
    else 份额充足
        APPLY->>EVT: sendEsignSendMessage()
        EVT-->>APPLY: 事件已投递
        APPLY-->>CLIENT: true
    end
    Note over CONS,SUP: 异步段：daemon 消费并调用供应商
    EVT->>CONS: Cloud Stream 投递 EsignSendInput
    CONS->>SEND: onEvent 调用 handleMsg()
    SEND->>SEND: generateEsignRecord()
    SEND->>FACADE: initiateSign()
    FACADE->>API: batchSignContract()
    API->>SUP: 创建签署任务
    SUP-->>API: taskId / 签署链接
    API-->>SEND: 发起结果
    SEND-->>EVT: 状态变更事件（后续通知）"""

FLOW = f"""flowchart TB
{CLASSDEFS}

    START["HTTP 入口<br/>POST /v1/esign/apply 或 digitalContracts/initiate"]
    FILTER["MultiTenancySchemaFilter<br/>设置租户 schema"]
    AUTH["BizAccessTokenInterceptor<br/>token 校验"]
    VALID{{"validateApplyParam()<br/>模块 / 模板 / 印章 / 人员"}}
    TPL["EsignTemplateServiceImpl.getDetail()<br/>读取模板与签署方"]
    ERRV["Ihr360Exception<br/>模板不存在 / 禁用 / 印章未审核"]
    BUILD["buildSignParamVO()<br/>VO → SignParamVO"]
    BATCH["handleBatchSend()<br/>batchId + batchSize"]
    LOCK{{"合同/协议且有关联记录 ?"}}
    LOCKOP["ContractAgreementSignLockManager<br/>checkAndAddLock"]
    PAY{{"saveServiceOrder()<br/>合同份额充足 ?"}}
    ERRP["合同份额不足<br/>请先充值"]
    INVITE["sendStaffInvite()<br/>免登录前置，失败不影响主流程"]
    EVENT["EsignEventServiceImpl<br/>sendEsignSendMessage()"]
    CONS["EsignSendConsumer.onEvent<br/>EsignSendInput"]
    GEN["EsignSendServiceImpl.handleMsg()<br/>generateEsignRecord"]
    RENDER["WordFileGenerateConsumer / DynamicTemplateGenerateFileConsumer<br/>文件渲染"]
    FACADE["InitiateSignParamFacade.initiateSign()<br/>SupplierHandlerFactory"]
    SUPAPI["SignApiClient.batchSignContract()<br/>电子签供应商"]
    DONE["签署任务创建完成<br/>状态变更事件通知"]

    START --> FILTER --> AUTH --> VALID
    VALID -->|"不通过"| ERRV
    VALID -->|"通过"| TPL --> BUILD --> BATCH
    BATCH --> LOCK
    LOCK -->|"是"| LOCKOP --> PAY
    LOCK -->|"否"| PAY
    PAY -->|"否"| ERRP
    PAY -->|"是"| INVITE --> EVENT --> CONS --> GEN
    GEN --> RENDER --> FACADE --> SUPAPI --> DONE

    class START,FILTER,AUTH,VALID,BUILD,BATCH,LOCK,LOCKOP newc
    class TPL,PAY oldc
    class EVENT,CONS,GEN,RENDER,FACADE warnc
    class SUPAPI extc
    class ERRV,ERRP errc"""

TREE = [
    {
        "t": "module", "n": "ihr360-roster-plugin-container · 入口层", "b": "new", "doc": "entry-app",
        "children": [
            {
                "t": "pkg", "n": "com.ihr360.roster.plugin（启动装配）", "doc": "entry-app",
                "children": [
                    {"t": "class", "n": "Ihr360RosterPluginProviderApplication", "b": "new", "doc": "entry-app", "kw": ["Ihr360RosterPluginProviderApplication"],
                     "children": [
                         {"t": "method", "n": "main()：Spring Boot 启动", "b": "new", "doc": "entry-app", "kw": ["main()", "scanBasePackages"]}
                     ]},
                    {"t": "class", "n": "MultiTenancySchemaFilter", "b": "new", "doc": "entry-app", "kw": ["MultiTenancySchemaFilter"]},
                    {"t": "class", "n": "BizAccessTokenInterceptor", "b": "new", "doc": "entry-app", "kw": ["BizAccessTokenInterceptor"]}
                ]
            },
            {
                "t": "pkg", "n": "…controller.esign.secondparty", "doc": "entry-controller",
                "children": [
                    {"t": "class", "n": "EsignProcess2ndController", "b": "new", "doc": "entry-controller", "kw": ["EsignProcess2ndController"],
                     "children": [
                         {"t": "method", "n": "apply()：POST /v1/esign/apply", "b": "new", "doc": "entry-controller", "kw": ["apply()", "/v1/esign/apply"]},
                         {"t": "method", "n": "applyInitiate()：业务流自动发起", "b": "new", "doc": "entry-controller", "kw": ["digitalContracts/initiate"]}
                     ]}
                ]
            },
            {
                "t": "pkg", "n": "…manager", "doc": "process-manager",
                "children": [
                    {"t": "class", "n": "EsignProcessManager", "b": "new", "doc": "process-manager", "kw": ["EsignProcessManager"],
                     "children": [
                         {"t": "method", "n": "validateApplyParam()：模块/模板/印章/人员校验", "b": "new", "doc": "process-manager", "kw": ["validateApplyParam()"]},
                         {"t": "method", "n": "buildSignParamVO()：VO → SignParamVO", "b": "new", "doc": "process-manager", "kw": ["buildSignParamVO()"]}
                     ]}
                ]
            }
        ]
    },
    {
        "t": "module", "n": "ihr360-roster-plugin-project · e-sign 领域层", "b": "old", "doc": "apply-manager",
        "children": [
            {
                "t": "pkg", "n": "web-api · 批处理编排", "doc": "apply-manager",
                "children": [
                    {"t": "class", "n": "EsignApplyManager", "b": "new", "doc": "apply-manager", "kw": ["EsignApplyManager"],
                     "children": [
                         {"t": "method", "n": "handleBatchSend()：批次+扣费+事件", "b": "new", "doc": "apply-manager", "kw": ["handleBatchSend()", "batchId"]},
                         {"t": "method", "n": "saveServiceOrder()：份额校验与订单", "b": "mod", "doc": "billing", "kw": ["saveServiceOrder()", "合同份额不足"]}
                     ]}
                ]
            },
            {
                "t": "pkg", "n": "core · 模板与主体服务", "doc": "template-service",
                "children": [
                    {"t": "class", "n": "EsignTemplateServiceImpl", "b": "old", "doc": "template-service", "kw": ["EsignTemplateServiceImpl"],
                     "children": [
                         {"t": "method", "n": "getDetail()：模板详情 + 签署方配置", "b": "old", "doc": "template-service", "kw": ["getDetail()"]}
                     ]},
                    {"t": "class", "n": "EsignCorporationServiceImpl", "b": "old", "doc": "corp-service", "kw": ["EsignCorporationServiceImpl", "getCompanySupplier"]}
                ]
            },
            {
                "t": "pkg", "n": "event · 事件发送", "doc": "event",
                "children": [
                    {"t": "class", "n": "EsignEventServiceImpl", "b": "mod", "doc": "event", "kw": ["EsignEventServiceImpl", "sendEsignSendMessage"]}
                ]
            },
            {
                "t": "pkg", "n": "daemon-api · 异步消费", "doc": "daemon",
                "children": [
                    {"t": "class", "n": "EsignSendConsumer", "b": "mod", "doc": "daemon", "kw": ["EsignSendConsumer", "onEvent", "EsignSendInput"]},
                    {"t": "class", "n": "EsignSendServiceImpl", "b": "mod", "doc": "daemon", "kw": ["EsignSendServiceImpl", "handleMsg", "generateEsignRecord"]},
                    {"t": "class", "n": "WordFileGenerateConsumer / DynamicTemplateGenerateFileConsumer", "b": "mod", "doc": "render", "kw": ["WordFileGenerateConsumer", "DynamicTemplateGenerateFileConsumer"]},
                    {"t": "class", "n": "InitiateSignParamFacade", "b": "mod", "doc": "supplier-facade", "kw": ["InitiateSignParamFacade", "initiateSign()", "SupplierHandlerFactory"],
                     "children": [
                         {"t": "method", "n": "initiateSign()：供应商统一入口", "b": "mod", "doc": "supplier-facade", "kw": ["initiateSign()"]}
                     ]}
                ]
            },
            {
                "t": "pkg", "n": "supplier sdk · 外部适配", "doc": "supplier-sdk",
                "children": [
                    {"t": "class", "n": "SignApiClient", "b": "old", "doc": "supplier-sdk", "kw": ["SignApiClient", "batchSignContract"]}
                ]
            }
        ]
    },
    {
        "t": "module", "n": "外部依赖 · Feign / DB / 供应商", "b": "old", "doc": "external",
        "children": [
            {
                "t": "pkg", "n": "Feign 客户端", "doc": "external",
                "children": [
                    {"t": "class", "n": "Ihr360StaffMiddleFeignClient", "b": "old", "doc": "external", "kw": ["Ihr360StaffMiddleFeignClient"]},
                    {"t": "class", "n": "AuthorizationCenterProviderFeignService", "b": "old", "doc": "external", "kw": ["AuthorizationCenterProviderFeignService"]},
                    {"t": "class", "n": "CompanyAccountFeign / ServiceOrderFeign", "b": "old", "doc": "external", "kw": ["CompanyAccountFeign", "ServiceOrderFeign"]},
                    {"t": "class", "n": "Ihr360WordFeignClient", "b": "old", "doc": "external", "kw": ["Ihr360WordFeignClient"]}
                ]
            },
            {
                "t": "pkg", "n": "DAO 与供应商", "doc": "supplier-sdk",
                "children": [
                    {"t": "class", "n": "EsignRecordDao / EsignTemplateDao", "b": "old", "doc": "template-service", "kw": ["EsignRecordDao", "EsignTemplateDao"]},
                    {"t": "class", "n": "电子签供应商（法大大 / 契约锁）", "b": "old", "doc": "supplier-sdk", "kw": ["电子签供应商"]}
                ]
            }
        ]
    }
]

def strip_doc_from_groups(nodes):
    for node in nodes:
        if node.get("t") in ("module", "pkg"):
            node.pop("doc", None)
        if node.get("children"):
            strip_doc_from_groups(node["children"])

strip_doc_from_groups(TREE)

DOCS = [
    {
        "id": "entry-app",
        "b": "新增",
        "t": "Ihr360RosterPluginProviderApplication — provider 容器启动入口",
        "f": "ihr360-roster-plugin-container/.../Ihr360RosterPluginProviderApplication.java",
        "body": """<ul>
          <li><b>定位</b>：provider 容器启动类，<code>main()</code> 走 Spring Boot；war 部署由 <code>configure()</code> 接管。</li>
          <li><b>装配范围</b>：<code>scanBasePackages</code> 同时扫描 <code>com.ihr360.roster.plugin</code> 与 <code>com.ihr360.esign.plugin</code>，所以 controller 在 container、服务在 project 仍能互相注入。</li>
          <li><b>租户入口</b>：<code>MultiTenancySchemaFilter</code> 注册为 order=1 的全局 Filter，companyId 决定数据库 schema。</li>
          <li><b>Token 入口</b>：<code>BizAccessTokenInterceptor</code> 在 controller 前校验 token；<code>@AuditLog</code> 记录电子签操作。</li>
          <li><b>配置现实</b>：本地 resources 只有 <code>logback-ihr360.xml</code>，无 application.yml，业务配置来自配置中心。</li>
        </ul>"""
    },
    {
        "id": "entry-controller",
        "b": "新增",
        "t": "EsignProcess2ndController — 电子签 2ndparty 入口",
        "f": "container/.../controller/esign/secondparty/EsignProcess2ndController.java",
        "body": """<ul>
          <li><b>两个入口</b>：<code>POST /2ndparty/api/v1/esign/apply</code> 走人工发起；<code>/v1/esign/digitalContracts/initiate</code> 走业务流引擎自动发起。</li>
          <li><b>apply()</b> 三步：validateApplyParam → buildSignParamVO → handleBatchSend，成功返回 true。</li>
          <li><b>applyInitiate()</b> 额外取主管理员、Redisson 7 天幂等键 <code>BUSINESS:companyId:recordId</code>，失败也返回结构化 <code>IHR360ResponseEntity</code>。</li>
          <li><b>易错点</b>：撤销原因必填、批量撤销最多 100 条；此控制器只做编排，真正的领域逻辑都在 project 模块。</li>
        </ul>"""
    },
    {
        "id": "process-manager",
        "b": "新增",
        "t": "EsignProcessManager — 参数校验与 VO 组装",
        "f": "container/.../manager/EsignProcessManager.java",
        "body": """<ul>
          <li><b>validateApplyParam()</b> 校验模块编码、企业已认证、模板启用且属于该模块、模板签署方配置、印章状态/持有人、人员列表不超过 1000 且证件姓名合规。</li>
          <li><b>buildSignParamVO()</b> 按模板 signerParamDTOS 映射三类签署方：员工本人、员工领导、企业（含印章持有人）。</li>
          <li><b>设计点</b>：法定代表人姓名开关 <code>LEGAL_NAME</code> 开启时，员工证件姓名为空会直接拒绝发起。</li>
        </ul>"""
    },
    {
        "id": "apply-manager",
        "b": "调整",
        "t": "EsignApplyManager — 批处理编排（同步段终点）",
        "f": "project/.../web-api/controller/manager/EsignApplyManager.java",
        "body": """<ul>
          <li><b>handleBatchSend()</b> 顺序：加锁 → 取供应商 → 计算 batchSize → 生成 batchId → 扣份额/计费 → 邀请绑定 → 发事件 → 释放锁。</li>
          <li><b>batchSize</b> 来自 <code>documentService.findSuitStaffsRange()</code>，按每个员工适用文件数累加，不是简单人数。</li>
          <li><b>邀请绑定</b> 是免登录前置条件，但异常被 catch 且只打日志，不影响主流程。</li>
          <li><b>分叉</b>：有个人签署方走 <code>executeStaffSend()</code>，无个人签署方走 <code>executeStaffSendNonePersonalSignatory()</code>。</li>
        </ul>"""
    },
    {
        "id": "billing",
        "b": "复用",
        "t": "saveServiceOrder — 份额校验与订单幂等",
        "f": "project/.../EsignApplyManager#saveServiceOrder",
        "body": """<ul>
          <li><b>分布式锁</b>：<code>@UseRLock(area="ihr360-esign-plugin", maxLockTime=30000, WAIT)</code>，防止并发重复扣费。</li>
          <li><b>供应商分流</b>：<code>QIYUESUO</code>（契约锁）直接 return，不走份额扣减；其他供应商走法大大份额体系。</li>
          <li><b>校验</b>：<code>CompanyAccountFeign.getCompanyAccountV2()</code> 取数字合同份额，不足抛「合同份额不足，请先充值！」。</li>
          <li><b>幂等</b>：<code>ServiceOrderFeign.getServiceOrderByRelativeDataId()</code> 已存在订单则不重复保存。</li>
        </ul>"""
    },
    {
        "id": "template-service",
        "b": "复用",
        "t": "EsignTemplateServiceImpl — 模板与签署方配置中心",
        "f": "project/.../core/service/impl/EsignTemplateServiceImpl.java",
        "body": """<ul>
          <li><b>职责</b>：模板详情、签署方参数、变量、附件、权限与文件渲染的领域服务，主链路用 <code>getDetail()</code> 取模板。</li>
          <li><b>依赖</b>：EsignTemplateDao / EsignTemplateSignerDao / EsignTemplateAnnexDao 等 DAO，以及动态模板、员工中台 Feign。</li>
          <li><b>坑</b>：模板 <code>enabled=false</code>、签署方为空、签署方式/意愿认证/强制阅读时间缺失都会让发起失败。</li>
        </ul>"""
    },
    {
        "id": "corp-service",
        "b": "复用",
        "t": "EsignCorporationServiceImpl — 主体、印章与供应商选择",
        "f": "project/.../core/service/impl/EsignCorporationServiceImpl.java",
        "body": """<ul>
          <li><b>职责</b>：企业认证主体、默认主体、印章与持有人查询，业务流入口用它组装 <code>sendCompanyMainBodyId</code>。</li>
          <li><b>供应商</b>：<code>EsignCompanySupplierActivationService.getCompanySupplier(companyId)</code> 决定租户使用哪家电子签供应商。</li>
          <li><b>细节</b>：印章状态非 SUCCESS、被禁用或删除，持有人未授权，都会在参数校验阶段被拒绝。</li>
        </ul>"""
    },
    {
        "id": "event",
        "b": "调整",
        "t": "EsignEventServiceImpl — 同步到异步的分界线",
        "f": "project/.../event/service/impl/EsignEventServiceImpl.java",
        "body": """<ul>
          <li><b>职责</b>：把 <code>SignParamDTO</code> 包装成 <code>EsignSendMessage</code>，通过 Cloud Stream 投递到 <code>EsignSendInput</code>。</li>
          <li><b>同步返回</b>：事件投递成功后 controller 即可返回 true；后续生成记录、渲染文件、调用供应商都在 daemon 异步完成。</li>
          <li><b>调试入口</b>：本地看不到 daemon 日志时，先查事件是否发出，再查 <code>EsignSendConsumer.onEvent()</code> 是否消费。</li>
        </ul>"""
    },
    {
        "id": "daemon",
        "b": "调整",
        "t": "EsignSendConsumer / EsignSendServiceImpl — 异步消费主段",
        "f": "project/.../daemon-api/consumer/EsignSendConsumer.java",
        "body": """<ul>
          <li><b>消费</b>：<code>@StreamListener(EsignSendInput.TID_NOTIFY_ESIGN_SEND_TOPIC)</code>，带 <code>@Idempotence</code> 与 <code>@FallbackToEventTable</code>。</li>
          <li><b>handleMsg()</b>：设置租户 schema → 解析 staffId → 查适用文档 → 生成签署记录 → 过滤无文档员工 → 文件渲染 → 保存批次关系。</li>
          <li><b>易错点</b>：在线编辑模板与上传模板走不同渲染消费者，但二者最终都汇入 <code>InitiateSignParamFacade</code>。</li>
        </ul>"""
    },
    {
        "id": "render",
        "b": "调整",
        "t": "WordFileGenerateConsumer / DynamicTemplateGenerateFileConsumer — 文件渲染",
        "f": "project/.../daemon-api/consumer/",
        "body": """<ul>
          <li><b>职责</b>：把模板 + 员工变量渲染成实际签署文件；在线编辑模板走动态模板链路，上传模板走 Word 文件生成链路。</li>
          <li><b>外部调用</b>：渲染阶段会调用 <code>Ihr360WordFeignClient.generate()</code> 与文件服务。</li>
          <li><b>汇合点</b>：渲染完成后构造 <code>SignRequest</code>，交给 <code>InitiateSignParamFacade.initiateSign()</code>。</li>
        </ul>"""
    },
    {
        "id": "supplier-facade",
        "b": "调整",
        "t": "InitiateSignParamFacade — 供应商统一发起入口",
        "f": "project/.../daemon-api/consumer/facade/InitiateSignParamFacade.java",
        "body": """<ul>
          <li><b>三步</b>：取租户供应商编码 → <code>SupplierHandlerFactory.getHandler()</code> 选参数处理器 → <code>generateSignParams()</code> → <code>SignApiClient.batchSignContract()</code>。</li>
          <li><b>扩展点</b>：新增供应商 = 加一个 <code>SupplierParamHandler</code> 实现并注册到工厂，不改主链路。</li>
          <li><b>失败表现</b>：handler 为 null 抛「supplierParamHandler is null」；SDK 调用失败由上层更新失败原因并退款。</li>
        </ul>"""
    },
    {
        "id": "supplier-sdk",
        "b": "复用",
        "t": "SignApiClient — 外部电子签 SDK",
        "f": "project/.../esign/supplier/sdk/certification/client/SignApiClient.java",
        "body": """<ul>
          <li><b>职责</b>：封装法大大 / 契约锁的 HTTP 契约，主链路调用 <code>batchSignContract()</code> 创建签署任务。</li>
          <li><b>相关能力</b>：<code>signContractUrl()</code>、<code>cancelSignContract()</code> 用于撤销；<code>BillingApiClient</code> 记账单。</li>
          <li><b>结果</b>：返回 taskId / 签署链接，后续由状态变更事件驱动通知与业务流回调。</li>
        </ul>"""
    },
    {
        "id": "external",
        "b": "复用",
        "t": "外部 Feign 与存储 — 新人最常迷路的地方",
        "f": "container/feign · project/web-api/controller/feign · */dao",
        "body": """<ul>
          <li><b>员工中台</b>：<code>Ihr360StaffMiddleFeignClient</code> 提供员工信息、汇报关系、合同记录、状态更新。</li>
          <li><b>权限中心</b>：<code>AuthorizationCenterProviderFeignService.findAdminByCompanyId()</code> 取主管理员。</li>
          <li><b>账务</b>：<code>CompanyAccountFeign</code> 查份额，<code>ServiceOrderFeign</code> 记订单。</li>
          <li><b>文件</b>：<code>Ihr360WordFeignClient</code> 生成文件，<code>FileSystemService</code> 取 URL。</li>
          <li><b>存储</b>：<code>EsignRecordDao</code> / <code>EsignTemplateDao</code> 落在按 companyId 隔离的 schema。</li>
        </ul>"""
    }
]

TOUR = [
    {"tab": "over", "tree": None, "sl": "全景鸟瞰", "title": "第 1 站 · 全景鸟瞰",
     "text": "这张图只讲一条链路：电子签发起。颜色按新人视角分层：绿色=入口层（container），灰色=领域层（project 既有服务），橙色=异步层（daemon 消费者），蓝色=外部依赖。右侧卡片徽标同样借用分层语义（新增=入口、调整=异步、复用=领域/外部），<b>不代表本次代码变更</b>。当前行为已按 develop@64443202a 源码核对，不是改后蓝图。"},
    {"tab": "over", "tree": "Ihr360RosterPluginProviderApplication", "sl": "启动装配", "title": "第 2 站 · 启动装配",
     "text": "先看左树里的启动类：<code>main()</code> 通过 <code>scanBasePackages</code> 同时装入 container 与 e-sign 领域包。记住 <code>MultiTenancySchemaFilter</code> 和 <code>BizAccessTokenInterceptor</code>，它们是所有请求的必经之门。"},
    {"tab": "seq", "tree": "EsignProcess2ndController", "sl": "请求入口", "title": "第 3 站 · 两个请求入口",
     "text": "切到时序图顶部：人工入口 <code>/v1/esign/apply</code> 与业务流入口 <code>digitalContracts/initiate</code> 都汇入 <code>EsignProcessManager</code>。业务流入口多一步管理员查询和 Redisson 幂等。"},
    {"tab": "flow", "tree": "EsignProcessManager", "sl": "参数校验", "title": "第 4 站 · 参数校验与 VO 组装",
     "text": "流程图上半段：<code>validateApplyParam()</code> 检查模块、模板、印章和人员；<code>buildSignParamVO()</code> 把 VO 转成内部 <code>SignParamVO</code>。模板或印章不合规会在这一站直接抛异常。"},
    {"tab": "flow", "tree": "EsignApplyManager", "sl": "批处理编排", "title": "第 5 站 · 批处理编排",
     "text": "<code>handleBatchSend()</code> 是同步段终点：加锁、算 batchId、扣份额、发邀请、投递事件。注意 batchSize 按文件数算，邀请绑定失败不会中断主流程。"},
    {"tab": "seq", "tree": "EsignEventServiceImpl", "sl": "事件切换", "title": "第 6 站 · 同步转异步",
     "text": "时序图中部：<code>sendEsignSendMessage()</code> 之后，HTTP 请求就返回了。后面的记录生成、文件渲染、调用供应商都在 daemon 侧异步完成——新人排查问题时要跨这两个进程看日志。"},
    {"tab": "seq", "tree": "EsignSendConsumer", "sl": "异步消费", "title": "第 7 站 · daemon 消费主段",
     "text": "<code>EsignSendConsumer.onEvent()</code> 接住 <code>EsignSendInput</code>，交给 <code>EsignSendServiceImpl.handleMsg()</code>：生成签署记录、过滤无文档员工、按模板类型走不同渲染链路。"},
    {"tab": "flow", "tree": "InitiateSignParamFacade", "sl": "供应商调用", "title": "第 8 站 · 调用外部供应商",
     "text": "流程图末段：两条渲染链路都汇入 <code>InitiateSignParamFacade.initiateSign()</code>，由 <code>SupplierHandlerFactory</code> 选参数处理器，最终 <code>SignApiClient.batchSignContract()</code> 调用电子签供应商。"},
    {"tab": "over", "tree": None, "sl": "自由探索", "title": "第 9 站 · 自由探索",
     "text": "导览走完了。现在可以点任意树节点、图节点或说明卡，三方会联动高亮并画连线；左树支持搜索。后续想看撤销链路，可以从 <code>EsignRecord2ndController</code> 再起一张图。"}
]

data = {
    "meta": {
        "title": "ihr360-roster-plugin · 电子签发起主链路新人地图",
        "h1": "电子签发起主链路 · 新人地图",
        "subtitle": "真实基线 <b>develop@64443202a</b> · 2026-12-11 · container 入口 → project e-sign 主链路（已核对当前代码，非改后蓝图）",
        "stats": [
            {"num": "11", "lbl": "顶层模块"},
            {"num": "2460", "lbl": "Java 文件"},
            {"num": "9", "lbl": "导览站"}
        ],
        "project": "com.ihr360.roster.plugin · com.ihr360.esign.plugin",
        "docCap": "节点说明 · 电子签发起主链路",
        "slug": "roster-esign-onboarding-v1",
        "welcomeSub": "基线 develop@64443202a · 入口 → 校验 → 批处理 → 事件 → daemon → 供应商 SDK",
        "welcomeItems": [
            {"icon": "🧭", "html": "点顶部<b>「跟着流程走」</b>，9 站走完一次电子签发起，每站自动定位联动"},
            {"icon": "🔍", "html": "左侧工程树支持<b>搜索过滤</b>，可按类名快速跳转到图和说明卡"},
            {"icon": "🔗", "html": "树 / 图 / 说明卡<b>三方点击联动</b>，连线直达；颜色按入口/领域/异步/外部分层"}
        ]
    },
    "tabs": ["over", "seq", "flow"],
    "over": OVER,
    "seq": SEQ,
    "flow": FLOW,
    "tree": TREE,
    "docs": DOCS,
    "tour": TOUR
}

out = Path(__file__).with_name("map-data.json")
out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(out)
