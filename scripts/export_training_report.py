"""根据《专业实训模板（集中）.doc》生成填好的集中实训报告。

用法：python scripts/export_training_report.py
前置：先跑 scripts/prepare_training_tpl.ps1，把 docs/templates/专业实训模板（集中）.doc 转成 %TEMP%/tpl.docx
产物：docs/report/专业实训（集中）报告-软件工程232-2330142026-张伟.docx

要点：
- 只保留前半部分「集中实习」，删除后半部分「分散实习」
- 模板只给了 2 个周志表格，按同样版式复制到 16 个并全部填写
- 周志摘要内容取自 docs/report/周志/第NN周.md，突出难点与重点
"""
import os
import sys
import copy
import datetime
import re

from docx import Document
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(os.environ.get("TMPDIR", r"C:\Users\zw\AppData\Local\Temp"), "tpl.docx")
OUT = os.path.join(ROOT, "docs", "report", "专业实训（集中）报告-软件工程232-2330142026-张伟.docx")

# ---------------------------------------------------------------- 周志摘要
# 每周「项目内容摘要（难点、重点）」，依据 docs/report/周志/第NN周.md 浓缩
SUMMARIES = [
"重点：通读《项目介绍》《项目需求描述》与资料包，确认技术栈硬约束（Spring Boot 2.5.3 + JDK 17、Vue 2.6.11 + Element UI、MySQL 8、Nginx 1.20.1、Node 22.13.0），梳理八大功能模块与两类角色，明确扩展需求为数据面板和高德地图，并按官方 10 天计划排出进度。难点：资料包中并无可编译源码，只有配置类、图片、样式与 bin_text.sql，工程需自行搭建；且 1.2、2.1、1.3 三处描述互相矛盾——1.2 列了用户管理模块而 2.1 没有，2.1 漏了销售地点模块，1.3 说医师可看 7 类信息而种子数据只给 5 个菜单。处理是逐条记录矛盾并定下裁决规则：验收看任务清单，功能理解看 1.3 原文，菜单数以种子数据为准。",
"重点：装齐 JDK 17、Maven 3.9.11、Node 22.13.0、MySQL 8.0（MySQL09）、IDEA、VS Code；导入 bin_text.sql 核对 17 张表、16 账号、6 药品、18 药店、11 权限节点；用 reset_pwd.sql 统一演示口令；写 scripts/env.sh 收敛 PATH 与 DB 环境变量，另起 3307 隔离实例与 db.sh。难点：git-bash（MSYS）下 mvn 报 plexus-classworlds 缺失，系 bash 包装脚本被路径转换破坏，改为包一层调原生 mvn.cmd；系统 Node 为 26.x，Vue CLI 5 + webpack 5 不稳，用 msiexec /a 把 22.13 解到 .dev/node22 而不动系统版本。收获是把版本锁定与调用方式全部脚本化，后续几周未再因环境停工。",
"重点：整理 2.1 功能性需求八类模块，标出不对称要求（城市无修改、医师要重置密码、药品要图片上传）；整理 1.3 角色权限与第 4 章扩展需求；完成报告第 1–3 章，画出「登录→按角色拿菜单→动态路由→模块 CRUD」业务主线。难点：三处资料矛盾不是笔误，而是散文需求、任务清单、种子数据由不同环节产出且未校对。处理是不擅自改数据，把矛盾与裁决规则一并写入报告；后来第 15、16 周扩菜单与补用户管理模块都靠这条规则给出依据。体会是需求分析的核心在于找出冲突并给出裁决，而非照抄文档。",
"重点：解析 17 张表并归为主数据、关联与字典、权限三类；理清 account↔doctor 一对一、drug↔sale 经 drug_sale 多对多、政策表多对一、permission.pid 自关联；确定 entity→dataobject→dto→model 四层实体与前端 api/router/store/views/mixins 分层；完成报告第 4、7 章。难点：官方任务书要求在 domain/do 包下建数据对象类，但 do 是 Java 关键字不能作包名，改用 domain.dataobject 并在注释注明；同类还有 artifactId 沿用官方拼写 medicai。另一收获是分层不为好看：AccountModel.from(dto) 只拷必要字段，密码永远到不了响应体。",
"重点：建后端 pom.xml（Spring Boot 2.5.3 parent、Druid/MyBatis/PageHelper/swagger2/jjwt/Lombok）、启动类与 application.properties（8080、mapper 路径、驼峰映射、上传限制），启用素材里的 SwaggerConfig/WebConfig/JacksonConfig；建 Vue 2.6.11 工程与 vue.config.js（publicPath './'、端口 9092）；建远端仓库并首次推送 90 个受管文件，.dev 与生成物不入库。难点：想用 Element Plus 美化界面，查证后它只支持 Vue 3，与锁定的 Vue 2.6.11 不兼容，留在 Element UI 2.15.14 并用自定义样式解决，结论写进交接文档。",
"重点：实现 Msg/PageBean/PageUtil/GlobalExceptionHandler 公共层，JwtUtil 签发解析与 JwtFilter（置于 UsernamePasswordAuthenticationFilter 之前），WebSecurityConfig 放行登录与静态资源、formLogin 交给四个 Handler、STATELESS + 关 CSRF + 开 CORS、@EnableGlobalMethodSecurity 启用 @RolesAllowed；实测管理员 20000、错口令 10000、无 token 10006、医师 ROLE_2 四态。难点：curl 测中文用户名 王小明4125 一直返回用户名或密码错误，实为 git-bash 的 curl 把 UTF-8 转 GBK、服务端按 UTF-8 解成乱码，加 server.servlet.encoding.force=true 解决；也学会区分产品 bug 与测试工具 artifact。",
"重点：后端 PermissionServiceImpl 按角色查 permission/role_permission 递归拼树，非 ROLE_1 把标题「管理」改「查询」；前端 utils/request.js 统一 baseURL、Bearer、code 判断与 10006 清状态，routeParse.js 用 require.context 把 component 字符串映射到 views/*/index.vue，router 登录后 addRoute 动态挂载；完成登录页与 Layout，E2E 跑通 9/5 菜单、路由跳转、退出与刷新保持。难点：导航守卫 next({...to, replace:true}) 致 router.replace 被判 redirected，webpack error overlay 全屏红屏；用 .catch(() => {}) 吞掉并注释原因。另修侧栏 220px 时菜单文字截断。",
"重点：先跑通药品模块（分页、drug_sale 关联表、图片上传、角色控制）再复制其余七个，最终 11 个 Controller 与 mapper XML 齐备；upload 接口写 uploads/ 用 UUID 防重名并返回相对路径；医师模块做 resetPassword 与新增时同步建 account；41 项接口用例通过。难点：MyBatis #{} 与 ${} 是预编译占位符和字符串替换之分，拼用户输入即注入风险，故全项目零 ${}，可选条件用 <where><if>；drug_sale 新增编辑须先删旧关联再插新关联，必须 @Transactional 包住，否则中途失败留半套关系。",
"重点：抽 mixins/crudPage.js 统一分页、关键字、弹窗、二次确认并留 idField 适配不同主键；九个页面只写 fetchList/initForm/toForm/save；补齐 api/admin 与九个 views；后端时间格式改 Jackson2ObjectMapperBuilderCustomizer；用 scripts/e2e/pages.js 做 14 项界面断言。难点：用户截图显示「操作」列被右边界裁切且 8 个页面全中，另有时间显示不全、药品功能溢出，原因是列宽加 fixed 固定列在 1440 宽下挤出容器、Element UI 默认不换行；调 min-width、show-overflow-tooltip 与固定时间列，并写机检脚本按「一类问题」修。体会是接口全绿替代不了界面测试。",
"重点：后端 GET /api/dashboard 出四个计数、职称分布、科室分布与三表 UNION ALL 的最新资讯；前端 ECharts 柱状图与环形饼图、resize/dispose；sql/sale_ext.sql 给 sale 加 lng/lat/address 并导入 18 条青岛坐标，utils/amap.js 加载高德 JS API 2.0，SaleManage 加地图开关、18 标记、选点与逆地理编码，实测选点回填 120.418424,36.088198。难点：地图首开白图报 INVALID_USER_SCODE，因 JS API 2.0 强制 securityJsCode 且 window._AMapSecurityConfig 必须在 loader 执行前设置；调对顺序后正常。另把硬编码 localhost:8080 的种子图地址改成相对路径。",
"重点：跑通 jar + dist + Nginx 部署链路，写 deploy/nginx.conf 与 scripts/deploy.sh；按官方「验收五下」逐条核对 80 端口登录页、管理员菜单 9 项、药品 6 行种子数据、上传图 naturalWidth>0、医师菜单 5 项，全部通过并写部署说明与 deploy.js 五项断言。难点：部署后 /image/ 图片全 404，因 nginx 普通前缀 location 被优先级更高的静态正则 ~* \\.(js|css|png|jpg)$ 抢走，两个反代 location 加 ^~ 前缀解决；该问题接口测试全绿也发现不了——页面能开、图全裂。另记 swagger-ui.html 须带末尾斜杠。",
"重点：17 条单测（JwtUtilTest/PermissionServiceImplTest/PageUtilTest）、35 条功能用例、32 项界面断言、7 条 BUG 清单；写报告九章并用 export_report.py 导出 docx（目录域、页脚页码、表格截图），经 Word COM 导出 PDF 首版 46 页。难点：页脚页码用空 w:fldSimple 挂在段落上，域无缓存结果致 Word 重排空转、导出 PDF 卡死几十分钟；改 fldChar(begin)+instrText(PAGE)+fldChar(end) 三段式，目录用目录域配 updateFields=true，Save 改 SaveAs2 到 %TEMP% 再 Copy-Item 且用纯英文路径。体会是每个结论都要有证据。",
"重点：用 export_ppt.py 生成 16 页答辩 PPT 并经 PowerPoint COM 导 PNG 逐页目检；写项目总结.md 与 export_summary.py、答辩提纲（10 个预设问答）；package.sh 按 01-报告/02-答辩/03-源码/04-测试/05-部署 分类打包，源码用 git archive 只含受管文件；清理调试产物，HANDOVER.md 移出版本库但本地保留。难点：大文件推 GitHub 超时并夹 schannel 握手抖动，改为把 docx 等生成物加入 .gitignore、只交重建脚本；目录页改 Word 目录域避免内容一改页码全错。收获是交付物要能重建而非塞二进制进仓库。",
"重点：按用户截图连修四轮（操作列裁切、时间显示、分页被顶出屏幕、药品图片 404），写 check-overflow/check-actions/diag-cols 机检；做 favicon 与登录页徽记并按用户要求把侧栏恢复原 HomeLogo.png；补 dev.sh、启停数据库 bat、启动说明与 IDE启动说明，数据源改 ${DB_HOST}/${DB_PORT} 占位默认连 3306，写一键导入脚本。难点：IDEA 启动报 NoSuchFieldError JCTree$JCImport.qualid，系 Spring Boot 2.5.3 管理的 Lombok 1.18.20 不认 JDK 21 的 javac 内部结构，pom 显式固定 1.18.34 并在文档写清三处 SDK 设置；另有 db.sh 用 Start-Process 拼参数被项目路径空格截断，需加内层双引号。",
"重点：对照需求散文与素材包补第二轮增强——POST /api/register 与 /user/register 注册页（只建 account 不写 doctor）、个人中心与 POST /api/account/password（身份取自 SecurityContext）、/api/accounts 账号管理（三条保护规则防删掉最后一个管理员）、按需求 1.3 把医师菜单从 5 扩到 8、首页资讯详情接口与弹窗。难点：素材 Register.png 实为「创新骨科临床应用系统」的页面框架，串了别的课设，只复用无文字的 RegisterBackground.jpg；更严重的是把 MySQL09 真实口令写进了受版本控制的 application.properties，改用 spring.config.import 引 application-local.properties 并加 .gitignore。体会是任务书做完不等于项目做完。",
"重点：补 9 模块排序（SortUtil 白名单 + PageHelper orderBy）、POI 生成 .xlsx 的导出接口与前端 blob 下载、8 类入参 Bean Validation 与前端同规则、operation_log 表 + AOP 切面日志、9 模块多条件搜索并让导出带上同一组条件；用 regression.js 跑两角色×11 页面 + 6 项冒烟，HTTP 错误 0、前端异常 0，同步报告第 10 章与交付物。难点：ORDER BY 不能用 #{} 占位，改用服务端白名单把前端字段映射成固定列名，未命中即不排序，实测注入串被忽略且数据表完好；导出若另写 SQL 会与页面筛选跑偏，改为直接复用列表服务（pageSize 上限 10000）。收获是两个「一致性」习惯比新功能更能防跑偏。",
]

PLACE = "校内（信息学部实验中心）"
POST = "软件开发（前后端开发）"
PROJ = "慧医数字医疗应用系统"


def set_cell(cell, text, size=10.5):
    """清空单元格并写入文本，保留表格结构。"""
    cell.text = ""
    p = cell.paragraphs[0]
    style_run(p.add_run(text), size)
    return p


FULL_PAGE_ROW = "10800"  # twips，约 19.1cm；A4 可用正文 13958，前 3 行 1153，留标题与页脚余量


def harden_table(t, n=1):
    """摘要行撑满整页（模板原版式），同时禁止行内断页。
    配合表前分页，表格从页首开始，固定高度不会把行推到下一页。"""
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        if i == 3:  # 项目内容摘要行
            h = trPr.find(qn("w:trHeight"))
            if h is None:
                h = OxmlElement("w:trHeight")
                trPr.insert(0, h)
            h.set(qn("w:val"), FULL_PAGE_ROW if n == 1 else "11766")
            h.set(qn("w:hRule"), "atLeast")
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))


def style_run(run, size=12):
    """宋体小四（12pt），中英文字体都显式指定。"""
    run.font.size = Pt(size)
    run.font.name = "宋体"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        rFonts.set(qn(attr), "宋体")


def split_summary(text):
    """把单段摘要拆成「重点 / 难点 / 处理与收获」2-3 个自然段。"""
    idx = text.find("难点：")
    if idx < 0:
        return [text.strip()]
    first, rest = text[:idx].strip(), text[idx:].strip()
    m = re.search(r"(?<=。)(处理是|收获是|体会是|结论是|最终|本周|回过头|另一个|做完|这周|最大的|从此|也)", rest)
    if m and m.start() > 60:
        return [first, rest[:m.start()].strip(), rest[m.start():].strip()]
    return [first, rest]


def set_cell_multiline(cell, parts, size=12):
    """写入分段文本：宋体小四、首行缩进两字、段后 6pt。"""
    cell.text = ""
    for i, part in enumerate(parts):
        para = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        para.paragraph_format.first_line_indent = Pt(size * 2)
        para.paragraph_format.space_after = Pt(6)
        style_run(para.add_run(part), size)


def week_range(n):
    start = datetime.date(2026, 9, 5) + datetime.timedelta(days=7 * (n - 1))
    end = start + datetime.timedelta(days=6)
    return f"{start.strftime('%Y.%m.%d')}-{end.strftime('%Y.%m.%d')}"


def fill_week_table(t, n):
    # 4x4：行0 日期/周次/实训地点/值；行1-3 标签 + 后三列合并为一个值格
    row0 = t.rows[0]
    set_cell(row0.cells[0], "日期", size=12)
    set_cell(row0.cells[1], f"第 {n} 周  {week_range(n)}", size=12)
    set_cell(row0.cells[2], "实训地点", size=12)
    set_cell(row0.cells[3], PLACE, size=12)
    set_cell(t.rows[1].cells[0], "实训岗位", size=12)
    set_cell(t.rows[1].cells[1], POST, size=12)
    set_cell(t.rows[2].cells[0], "项目名称", size=12)
    set_cell(t.rows[2].cells[1], PROJ, size=12)
    set_cell(t.rows[3].cells[0], "项目内容摘要（难点、重点）", size=12)
    set_cell_multiline(t.rows[3].cells[1], split_summary(SUMMARIES[n - 1]))


def main():
    doc = Document(TPL)

    # ---- 封面 ----
    cover = [
        "软件工程", "软件工程 232", "2330142026", "张伟", "卢春红",
        "2026年09月05日— 2026年12月27日", "2026-2027-1",
    ]
    for i, val in enumerate(cover):
        set_cell(doc.tables[0].rows[i].cells[1], val, size=12)

    # ---- 一、项目计划 ----
    t1 = doc.tables[1]
    set_cell(t1.rows[0].cells[1], PLACE)
    set_cell(t1.rows[1].cells[1], POST)
    set_cell(t1.rows[2].cells[1], PROJ)
    set_cell(t1.rows[4].cells[0],
             "以 Spring Boot 2.5.3 + Vue 2.6.11 前后端分离架构，实现面向医院管理员与医师的"
             "慧医数字医疗应用系统：八大主数据模块 CRUD、JWT 登录与按角色动态菜单、药品图片上传、"
             "首页数据面板、销售地点高德地图，并完成 Nginx 部署与测试验收。目的在于通过一个完整"
             "产业项目贯通需求分析、设计、编码、测试、部署与文档交付全过程。")
    set_cell(t1.rows[6].cells[0],
             "独立完成资料核对、环境搭建、数据库设计、后端认证与 11 个 Controller、前端 11 个页面"
             "与公共 mixin、两项扩展功能、部署脚本、测试用例与 E2E、九章报告与答辩材料、交付打包，"
             "以及第二轮 10 项增强功能与全量回归。")
    plan = ["环境搭建、需求与数据库设计、工程骨架、认证与动态路由；",
            "中期检查：八模块 CRUD 与前端页面联调；",
            "扩展功能、Nginx 部署、测试体系、报告与答辩材料；",
            "第二轮增强、全量回归、文档同步与实训总结。"]
    spans = ["第1-10周", "第11周", "第12-15周", "第16周"]
    for i, txt in enumerate(plan):
        # 该表行9-12 的 c0/c1 合并为「起止时间」，c2 才是「工作内容」
        set_cell(t1.rows[9 + i].cells[1], spans[i])
        set_cell(t1.rows[9 + i].cells[2], txt)

    # ---- 三、总结 ----
    summary = (
        "1. 实训的意义和目的：\n"
        "本次集中实训以慧医数字医疗应用系统为载体，把软件工程、数据库、Java Web、前端框架等"
        "前期课程串成一条完整链路。目的在于让学生按企业前后端分离的开发方式，经历需求分析、"
        "概要与详细设计、编码、测试、部署和交付的全过程，理解工程约束（版本锁定、接口契约、"
        "权限同源、部署差异）而不只是写出能跑的代码。\n\n"
        "2. 心得体会和收获：\n"
        "技术上真正吃透的是 Spring Security 过滤链与 JWT 的位置、菜单/路由/接口权限必须由同一套"
        "数据驱动、Nginx 反代匹配优先级导致的 404，以及 ORDER BY 拼接必须用白名单防注入。"
        "方法上最大的收获是每个结论都要有证据：接口返回码、真实浏览器截图、逐页目检，这三样"
        "救回了多个纯接口测试看不见的缺陷；也建立了「交付物要能重建」的习惯，所有 docx/pptx/"
        "pdf/zip 都有对应生成脚本。\n"
        "另一个认知变化是：任务清单全绿不等于项目做完。第二轮对照需求散文与素材包，又补了注册、"
        "用户管理、医师可见范围、导出、操作日志等 10 项功能，验收基线应该是需求而不是任务编号。"
        "不足也清楚：没有并发压测、浏览器兼容性窄、界面测试未入 CI，这是后续该补的方向。\n"
        "最终交付：11 个菜单、18 张表、52 次提交、51 页项目分析与设计报告（含图表）、16 页答辩 PPT、"
        "16 篇周志、全量回归 0 错误。"
    )
    set_cell(doc.tables[4].rows[0].cells[0], summary, size=10.5)

    # ---- 四、评价表（评价人填写，项目名称与学生先填） ----
    set_cell(doc.tables[5].rows[0].cells[1], PROJ)
    set_cell(doc.tables[5].rows[1].cells[1], "张伟（软件工程 232，2330142026）")

    # ---- 五、附录 ----
    t6 = doc.tables[6]
    set_cell(t6.rows[1].cells[2], "软件工程232-2330142026-张伟-慧医数字医疗应用系统")
    set_cell(t6.rows[2].cells[0], "2")
    set_cell(t6.rows[2].cells[1], "项目分析与设计报告、答辩 PPT、周志汇编、交付包")
    set_cell(t6.rows[2].cells[2], "见交付包 01-报告 / 02-答辩 / 06-周志 / 07-图表")

    # ---- 二、周志：由 2 张复制到 16 张 ----
    week_tbl = doc.tables[2]._tbl
    existing = [doc.tables[2], doc.tables[3]]
    fill_week_table(existing[0], 1)
    fill_week_table(existing[1], 2)
    harden_table(existing[0], 1)
    harden_table(existing[1], 2)

    # 关键：相邻 <w:tbl> 之间没有 <w:p> 时 Word 会自动把表格合并成一张，
    # 长摘要行随后被分页切开。模板第 2 周表后本就有空段落，以它为锚点，
    # 每插一张新表就紧跟一个段落，并把锚点移到该段落上。
    anchor = existing[1]._tbl.getnext()
    if anchor is None or anchor.tag != qn("w:p"):
        anchor = OxmlElement("w:p")
        existing[1]._tbl.addnext(anchor)
    for n in range(3, 17):
        new_tbl = copy.deepcopy(week_tbl)
        anchor.addnext(new_tbl)
        sep = OxmlElement("w:p")
        new_tbl.addnext(sep)
        anchor = sep
        from docx.table import Table
        tbl_obj = Table(new_tbl, doc.tables[0]._parent)
        fill_week_table(tbl_obj, n)
        harden_table(tbl_obj, n)

    # ---- 删除后半部分「分散实习」 ----
    body = doc.element.body
    children = list(body)
    cut = None
    seen = 0
    for i, el in enumerate(children):
        if el.tag == qn("w:p"):
            txt = "".join(n.text or "" for n in el.iter(qn("w:t")))
            if "信息学部" in txt:
                seen += 1
                if seen == 2:
                    cut = i
                    break
    if cut is None:
        raise SystemExit("未找到分散实习起始位置")
    for el in children[cut:]:
        if el.tag == qn("w:sectPr"):
            continue
        body.remove(el)

    doc.save(OUT)
    print("已生成：", OUT)


if __name__ == "__main__":
    main()
