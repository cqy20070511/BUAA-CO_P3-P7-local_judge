# 发布说明 · v1.2.3

2026-12-15

## 这是什么

北航计组 P3—P7 本地网页评测器的课程平台式多页面版本：

- P3：BASE + E01—E25，26 个题组、283 点，Logisim 2.7.1 `.circ`；
- P4：14 道加指令练习 + 2025 真题，18 个题组、60 点；
- P5：40 题、960 点；
- P6：42 题、1008 点（含 Q25 mrb / Q26 bel / Q27 lnb）；
- P7：27 个题组、854 点（基本强测 230 + 课上题 Q01—Q11 共 264 + 创新模拟题 M01—M15 共 360）；
- 合计 153 个题组、3165 个测试点。

## v1.2.3 更新

- P4 至 P7 的网页和命令行评测统一处理 `.v`、`.vh` 中的中文注释。支持 UTF-8（含 BOM）、GBK、GB18030，以及带 BOM 的 UTF-16 和 UTF-32。
- 编译前只处理临时副本，保留源码行号。长注释、注释中的 `module mips` 和仿真任务不再引发误报。字符串中的 `//` 和 `/*` 保持原样。
- P4 真题独立脚本在缺少旧题单时读取 `p4/cases.json`，支持相同的注释处理。
- 从 v1.2.2 升级只需重启服务。可运行 `python -m unittest test_rtl_source p7.test_p7` 复核。首次运行请先执行 `python prepare_data.py`。

## v1.2.2 更新

- P7 BASE 新增 B225–B230。测试覆盖 eret 时待决的中断、返回后第 1 至 3 拍的再次中断、错路 PC 提前触发和延迟槽返回。B225 属于本地额外压力测试。
- B181–B200 逐次检查 Timer 的 Cause、EPC、BD 和读回次数。P7 兼容带 GBK 中文注释的工程。
- 原基准 CPU 通过 230/230。返回空泡残留旧 PC 的 CPU 在原 224 点通过，新增 6 点全部报 WA。详见 [P7 验证报告](p7/验证报告.md)。
- 更新后运行 `python prepare_data.py`，再重启网页服务。用 `python -m unittest p7.test_p7` 运行独立回归测试。

## v1.2.1 新增

- P7 五级流水线 CPU 强测与 11 道课上题：
  - BASE：B001—B224，覆盖原有指令、冒险、CP0、异常、外部中断、双 Timer、运行中复位；
  - Q01 syscall、Q02 teq、Q03 tltiu、Q04 kernel space、Q05 privileged instruction；
  - Q06 EBase、Q07 withdraw、Q08 Watch、Q09 Memory Limitation、Q10 monitor、Q11 Integer Overflow。
- 新增 `p7/judge.py`、`p7/protocol/port_capture_tb.v` 和 P7 848 点测试；网页新增 P7 阶段、P7 题库与考试卡。
- 新增 P7 创新模拟题 M01—M15，每题 24 点，共 360 点；覆盖原子读清零、寄存器栈、一次性令牌、条件封存、CRC 等机制。
- 用原始 P7 CPU 实测：BASE **224 / 224 AC**；Q01 syscall **24 / 24 AC**。

## v1.1.1 新增

- P6 从 39 题 936 点扩展到 42 题 1008 点，新增三道题：
  - Q25 `mrb`：rs + LO、循环左移、无符号乘法、字节内位序反转；
  - Q26 `bel`：逐字节比较、恰好一对相等时延迟槽跳转并链接；
  - Q27 `lnb`：整字读取、按 rt 低 8 位选最接近字节、零扩展写 rt+idx。
- P6 测试点已按新题目重新生成，共 1008 个 `code.txt` / `expected.log`。

## v1.1.0 新增

- 左侧导航：课程公告、课下提交、课上考试、讨论区、用户中心、统计图、实验教程七个页面。
- P3 / P4 / P5 / P6 四个考试入口；进入后题目抽屉只显示对应阶段，顶部可切换阶段。
- 课下提交读取 `submissions/*/meta.json`，可下载当时上传的代码、回看结果、重新提交。
- 讨论区发帖/评论、用户中心本地资料、统计图热力图 + 能力雷达。
- 服务重启后 `?job=<id>` 可从 meta 恢复结果。

## 旧版发布资产（v1.1.0）

| 文件 | 用途 |
|---|---|
| `BUAA-CO-P3-P6-Local-Judge.zip` | **源码仓库包**：README、服务端、前端、P3/P4 测试、生成器、文档、截图；P5/P6 派生测试需运行 `prepare_data.py` 生成 |
| `P3_P4_P5_P6_网页改版_完整包.zip` | **完整运行包**：包含 P3/P4/P5/P6 全部测试点，解压即可启动，适合作为 Release 附件 |

校验值见 `CHECKSUMS.txt`。

## 快速验证

```powershell
# 源码仓库
python prepare_data.py
python server.py
# 打开 http://127.0.0.1:8766

# 完整包：解压后
.\P3_P4_P5_P6上机练习与评测\启动评测机.cmd
```

已验证：

- P3 BASE 通过新页面提交 4 / 4 AC（2.8 s）；
- P4-Q01 3 / 3 AC，P4-SPE 7 / 7，CABC 5 / 5，LHBOC 5 / 5，MIXED 1 / 1；
- P5-Q01 24 / 24 AC；P6-Q11 原平台编码 24 / 24 AC；
- 题库 123 题；页面在 1750×963、1024×800、390×844 下无横向溢出；
- 课下提交 3 条记录、P3 上传文件可下载；服务重启后 meta 仍可读；
- 讨论区发帖/评论/筛选/删除、用户中心保存、统计图热力图与雷达正常。

## 旧版上传说明（v1.1.0）

### 1. 源码仓库

```powershell
# 解压 BUAA-CO-P3-P6-Local-Judge.zip
cd BUAA-CO-P3-P6-Local-Judge
git init
git add .
git commit -m "P3-P6 local judge: platform-style multi-page UI"

# 在 GitHub 新建空仓库后
git branch -M main
git remote add origin https://github.com/<user>/BUAA-CO-P3-P6-Local-Judge.git
git push -u origin main
```

注意：`/tests/`、`/p5/tests/` 已被 `.gitignore` 忽略，克隆后需要运行一次 `python prepare_data.py`。

### 2. Release

1. 在仓库页面点 **Releases → Draft a new release**；
2. Tag 填 `v1.1.0`，标题填 `P3-P6 本地评测器 v1.1.0`；
3. 上传 `P3_P4_P5_P6_网页改版_完整包.zip` 作为附件；
4. 把本文件的“这是什么 / 快速验证”两节粘到说明里，发布。

## 已知限制

- P3 评测器只支持单一 32 位 RAM（4096 字，有效 3072 字）和课程 8 输出接口；四块 8 位 RAM 分银行的电路会报“存储器尺寸不匹配”，需要改电路或适配判题器。
- P3 的 E01—E25 和 P4 的 14 道练习是练习编码，不是官方原题编码。
- P5/P6 测试由 `prepare_data.py` 生成，约 87 MB，不提交 Git。
- 结果只代表本包练习标准，不代表官方隐藏测试。
