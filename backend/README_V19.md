# SWMM V19 — 年度淤积预测与清淤决策一体化系统（部署交接版）

**交接状态：2024/2025 历史展示已完成；2026 代理情景已完成全年沉积预测，动态清淤排序尚有一组水力质量检查未通过。** 本包保留原 V19 计算源码和参数，不放宽任何质量阈值，不提供虚构的2026正式排名。

## 0. 师兄快速部署（Windows）

将整个 ZIP 解压到任意可写目录，例如 `D:\swmm_local\V19_unified`。不要只复制 Python 文件；`inputs/`、`sediment/outputs/`、`priority/`、`V18_reference/`、`frontend/` 均为工程依赖。无需 GPU 或独立 SWMM GUI，后端调用 Python 的 `swmm-toolkit` 求解器。

**只看历史前端：** 直接用 Chrome/Edge 打开 `frontend/index.html`（2024、2025），不需要安装 Python。前端独立数据在 `frontend/data/frontend_data.json` 与 `frontend_data.js`，缺一不可（网页直接加载 JS；JSON 供第三方系统使用）。如果本地访问受限，按第2节启动本地 HTTP 服务。

**新电脑首次安装：** 打开 Anaconda Prompt，执行（已有正常 `swmm_calc` 环境可跳过创建及安装）：

```cmd
conda create -n swmm_calc python=3.11 -y
conda activate swmm_calc
cd /d D:\swmm_local\V19_unified
set PYTHONUTF8=1
python -m pip install -r requirements.txt
python -c "import numpy,pandas; from swmm.toolkit import solver; print('SWMM IMPORT OK')"
```

**检查输入，不进行求解：**

```cmd
python -u run_v19.py --input inputs\2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv --out runs\check_2026 --generate-only
```

预期 `2026 12 MONTH INPUTS VERIFIED`、`INPUTS VERIFIED`。

**选择其一运行：**

- 从头验证情景（独立的新目录，不覆盖附带的缓存）：

```cmd
python -u run_v19.py --input inputs\2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv --out runs\2026_fresh --workers 2 --budget-m3 500 --strategy none
```

- 继续本包附带的实际2026运行（Windows，原输入与配置保持不变）：

```cmd
python -u run_v19.py --input inputs\2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv --out runs\2026_scenario --workers 2 --budget-m3 500 --strategy none
```

第二条命令应显示 `2026 reuse completed sediment`，复用4组基准及337组成功单管段工况，再尝试 ML064 高负荷工况。不要修改输入、程序或 `config.json` 来绕过哈希检查。若不同平台、版本造成配置不一致，使用新目录从头运行。原工况复算仍可能不通过，详见第9节。

**使用新年度实测或用户提供的输入：** 填好 `inputs/2026_input.csv` 后按第4节执行；输入年份必须接续初始状态年份。不要把空白模板或历史代理输入当作实测数据。运行结束须看到 `COMPLETED` 且根目录 `job.json` 的 `status` 为 `completed`，才能查看该次运行生成的新年度前端。

### 目录及交接内容

| 路径 | 作用 |
|---|---|
| `run_v19.py` | 一体化年度入口 |
| `sediment/` | V17-D 双组分沉积核、原始网络及12个月水力模板 |
| `priority/` | V18兼容输入生成与动态水力评分、清淤方案 |
| `inputs/` | 年度CSV、历史代理输入、2025末NPZ状态、清淤记录模板 |
| `V18_reference/` | 原V18代码、历史输入、实际计算结果及备用前端 |
| `frontend/` | 历史前端程序及独立JSON/JS数据 |
| `export_v19.py` | 完成新年度后自动整合前端数据；也可手动重新导出 |
| `runs/2026_scenario/` | 已运行但未完成的2026代理情景，包含真实床层及水力缓存 |
| `HANDOFF_STATUS.json` | 交接状态、源文件及缓存核验信息 |
| `SHA256SUMS.txt` | 本包静态文件完整性清单（运行前核验；运行后结果文件可变化） |

本包附带的2026情景目录保留所有原始非 `.out` 文件（包括配置、状态、排名预测、INP、RPT、metrics.json）。为减小交接体积，未包含原运行的17个二进制 `.out` 文件。已完成沉积阶段及成功水力工况的缓存读取不依赖这些 `.out`；若要重新分析原时序输出，需另存原始 `2026_scenario.zip`。不把不完整的2026情景自动加入前端。

---

## 1. 版本定位

V15 已实现任意未来年度的逐月水力输入生成，但其预测状态为单组分；V17-D 提供双组分泥沙计算核和历史状态；V18 使用冻结的历史床层实施动态清淤水力复算。V19 将这三部分连成一个入口。**V17-D 物理参数、V18 综合评分等权重和水力评分阈值保持不变**。V18 原始代码及已经成功运行的历史结果完整保留在 `V18_reference/`，不覆盖历史验收结果。

V19 是后续年度的条件预测程序，不是已经验证的未来年度结果。网络几何和拓扑固定为现有六盘水截污管网（793条物理管段、2条辅助连接）。默认使用2025年各月的代表日入流形状和设计比例 DW 10%、MH 5%、主干85%，按目标年度月总水量重标定。沿线实际入流、SS和清淤记录仍存在不确定性。床层对月度水力的反馈尚未实现，保留 V17-D 单向耦合假设。V18复算采用含床层断面、12月代表日、1.0/1.25倍负荷；评价并非全年水力收益或最大安全输水能力。若月度无床水力出现节点溢流，V19停止泥沙计算，原因是原输运核未显式考虑溢流SS输出，不能直接外推。

## 2. 安装及直接查看

建议 Windows + Anaconda，解压到例如 `D:\swmm_local\V19_unified`。已能运行V18的电脑沿用 `swmm_calc` 环境，无需重装。

```cmd
conda activate swmm_calc
cd /d D:\swmm_local\V19_unified
set PYTHONUTF8=1
python -c "import numpy,pandas; from swmm.toolkit import solver; print('SWMM IMPORT OK')"
```

新电脑（原 Windows V18 环境版本记录）：

```cmd
conda create -n swmm_calc python=3.11 -y
conda activate swmm_calc
cd /d D:\swmm_local\V19_unified
set PYTHONUTF8=1
python -m pip install -r requirements.txt
```

`numba` 是 V17 核的可选加速项，未安装则自动使用 NumPy，计算可能较慢。如果现有环境运行正常，不必更改依赖；需要加速时可在单独测试环境安装兼容版本的 numba。

直接打开 `frontend/index.html`，可查看已附带的2024、2025历史真实运行结果。若浏览器限制本地文件，执行 `python -m http.server 8000 --bind 127.0.0.1` 并访问 `http://127.0.0.1:8000/frontend/`。此网页是结果展示，不直接发起求解任务。

## 3. 输入文件

| 文件 | 作用 |
|---|---|
| `inputs/2026_input.csv` | 空白的2026逐月输入表，填写后方可计算 |
| `inputs/2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv` | 将2025已有代理输入复制为2026情景，仅测试流程，绝非2026实测 |
| `inputs/historical_monthly_input.csv` | 原历史输入，供查阅，不等于全部实测 |
| `inputs/postclean_state_2025.npz` | 原V17-D 2025末已知清淤更新后的双组分完整质量状态 |
| `inputs/actual_cleaning_template.csv` | 实际年末清淤状态更新模板 |
| `sediment/outputs/.../hydraulics/2025/M01...M12_representative.inp` | 12个月原管网/代表日模板（非新的年份数据） |
| `sediment/outputs/2025Feb_single_baseline_v2/Feb2025_TOPO_BOTTLENECK_HH_ONLY.inp` | 网络属性/拓扑读取 |
| `V18_reference/backend/data/` | 已验收V18历史输入，供历史复现；未来预测不直接使用其冻结床层 |
| `frontend/data/frontend_data.json`、`.js` | 前端独立输入，初始为历史结果 |

月度CSV表头严格为 `year,month,total_water_m3,common_inlet_ss_mg_L`。水量单位m³/月，SS浓度mg/L（保持V17-D的公共入口代理口径，不把已经乘过4/3的值再输入）；每年1—12月完整填写，可把连续多个年度接在同一CSV中。空白、缺月、重复月份、负SS或非正水量直接拒绝。不自动补齐未知年份。2025末未定位的清淤记录未纳入初始床层更新，属于延续历史不确定性。

## 4. 运行一体化年度计算

首先使用明确标注的情景输入进行**仅输入生成**测试（不运行SWMM，不产生预测排名）：

```cmd
python -u run_v19.py --input inputs\2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv --out runs\check_2026 --generate-only
```

应显示 `2026 12 MONTH INPUTS VERIFIED` 和 `INPUTS VERIFIED`。

实际使用时填写 `inputs/2026_input.csv` 后执行：

```cmd
python -u run_v19.py --input inputs\2026_input.csv --out runs\2026 --workers 2 --budget-m3 500 --strategy none --input-kind user_supplied
```

一个命令自动：生成12个月SWMM输入→实际月水力求解→V17-D双组分泥沙输运→生成V18兼容厚度体积及理论评分输入→实际清淤对照SWMM复算→动态综合排名和等工程量方案→年末状态→前端独立数据。

如只想用代理情景完成演示，可把输入改成 `inputs\2026_SCENARIO_2025_PROXY_NOT_OBSERVED.csv`，输出目录改成 `runs\2026_scenario`，`--input-kind scenario`。结果不能当作2026实测验证。

### 策略及计算选项

- `--strategy none`（默认）：仍输出推荐清淤方案，但不执行推荐，年末保留全网床层；用于自然累积情景。
- `--strategy recommended`：假设在年末执行动态综合排序的预算方案；从预清床层按计划清除体积分数扣除，保存下年状态。仅为模拟执行，不是实际作业。
- `--strategy actual --cleaning-dir inputs\actual_cleaning`：每年需有 `YYYY_cleaning.csv`。表头 `pipe_id,covered_fraction,postclean_thickness_mm`，覆盖长度比例0–1（不含0）、清后厚度mm。无清淤年份可提供仅表头的文件。按观测残余床层同化；若观测清后量高于预测前量，记录为负清除量（同化修正），而非真实新增泥沙。程序暂不利用这些年末文件计算历史位置命中率。
- `--top 80` 默认：厚度、体积、理论综合、理论能力损失前80并集＋有床层非正坡；`--all` 对所有正床层物理管段复算。未复算管段无动态排名，不是低风险。
- `--budget-m3 500`：实际清淤试验体积预算，可按需要修改。候选不足时记录预算未用尽；对比时需检查各方案实际清除量是否相同。
- `--workers 2`：CPU并行。单管段每条2档负荷，并另有基准和组合复算；可能计算量很大。
- `--initial-state`：指定上一年度12月末V17-D/V19双组分状态，必须与现有网络及原参数兼容。默认 `inputs/postclean_state_2025.npz`。

每项综合权重1/3；厚度和体积在793条范围百分位归一化，水力收益在动态候选范围百分位归一化。V18规则保持：优先使用溢流避免量（1m³容差）和高水位负担减少量（0.01等效节点小时容差），均无区别才采用平均相对水深改善（1e-5容差）。高水位阈值0.8，负荷1/1.25。若全部无可区分水力变化，显式标记，不宣称高收益。前端蓝色图显示平均高水位缓解量；综合评分可能同时使用其他指标，应查 `score_definition.json`。

## 5. 连续预测2027、2028等年份

从2025末开始，可一次输入2026—2028连续36个月：

```cmd
python -u run_v19.py --input inputs\2026_2028_input.csv --out runs\2026_2028 --workers 2 --strategy recommended --budget-m3 500
```

也可在2026计算成功后单独计算2027：

```cmd
python -u run_v19.py --input inputs\2027_input.csv --initial-state runs\2026\2026\end_state_2026.npz --out runs\2027 --workers 2 --strategy none
```

不能拿2025末状态直接跳过2026—2029去预测2030；应输入连续年份，或提供真实兼容的2029末初始状态。当前初始状态仅保证与既有网络兼容；网络改造需重新建立和映射状态，不能直接套用。每个运行的前端包含历史2024/25与该次运行成功年度；单独运行2027不自动合并其他运行目录的2026结果。

## 6. 结果位置

`runs/2026/2026/`（输出路径名称可自定义）：

- `hydraulics/2026/`：逐月INP/RPT/OUT和15分钟源流量数据。
- `monthly_mass_audit.csv`：双组分质量守恒和厂端SS输出；`monthly_rankings_2026.json`：逐月床层。
- `final_ranked_2026.csv`：年末清淤前预测厚度与体积。
- `preclean_state_2026.npz`：清淤前完整状态；`end_state_2026.npz`：按策略更新的下一年度状态。
- `priority/data/`：程序自动生成的 V18 排序输入文件，无需手工准备。
- `priority_results/2026/all_pipe_dynamic_priority.csv`：全网793条记录，未复算动态名次留空。
- `priority_results/2026/individual_benefits.csv`：清淤前后水力对照收益。
- `priority_results/2026/cleaning_plan_new_dynamic.csv`：推荐清淤位置、清除量、残余厚度。
- `priority_results/equal_budget_hydraulic_comparison.csv`：四种排序方案组合水力复算对比。
- `priority_results/ranking_comparison.csv`：未来无验证记录时历史命中率留空，不显示0%作为错误率。
- `annual_summary.json`、`end_cleaning_applied.csv`：状态更新策略、清除量及存量审计。

前端：`runs/2026/frontend/index.html`，独立数据位于其 `data/frontend_data.json` 和 `.js`。支持年度下拉切换，历史与新年度排名颜色、清淤前后厚度、管段查询。图中清淤后厚度永远指该年度**推荐方案假设**，不一定等于所选真实年末状态更新策略。若需重新导出：`python export_v19.py --results runs\2026`。无需再修改年份硬编码。

## 7. 断点续算与复核

同一输入、参数、源码及输出目录执行原命令。已完成的年度沉积通过状态/排名/12月模板哈希复用；尚未完成沉积的年份重新计算；V18已保存成功的工况复用。更改输入或参数必须使用新输出目录。不要删除运行目录内的配置及缓存文件，也不要手工编辑生成的INP和结果。`job.json` 标记运行是否完整。

## 8. 原整合阶段测试与限制

- 使用2026代理情景生成12个月水力输入，通过；空白模板拒绝通过。
- 使用原2024末V17-D状态和用户实际SWMM 2025年1月输出、源数据进行真实历史回放：4075.06913327408 m³床层，与V17-D完全一致；厂端SS输出345570.62609210116 kg，与历史值仅约5e-9 kg差异。说明双组分状态衔接和沉积计算核保持一致。
- 根据两年原床层重新生成排序输入：理论能力损失、绝对恢复值、厚度/体积归一化、理论综合得分及排序一致；原候选集合2024 149条、2025 164条完全一致。
- 将历史床层仅作为结构测试夹具接入2026日期模板，V18任意年份的含淤积/全清输入生成成功。此测试不产生新的2026预测结果，不包含测试夹具结果作为预测。
- 前端JS语法通过；本环境浏览器访问本地文件被策略阻止，拆分新版网页尚未完成实际浏览器交互验证。保留原V18参考前端备用。
- 原整合阶段本环境没有可用SWMM求解器；随后用户电脑已执行2026真实求解，实际状态见第9节。当前交接环境仍未重新执行SWMM。

原始V18的历史参考位于 `V18_reference/`；可按其 README 单独复现。V19目前是已完成新年度沉积、尚待完成清淤排序闭环的可部署版本，后续需解决失败工况，再使用真实输入评估。不宣称已经提高原模型的厚度精度，也不宣称最大安全承载流量已经连续求解。


## 9. 2026年实际运行验收与已知阻塞（本次更新）

来源：用户上传的实际 `2026_scenario.zip`，非模拟填充数据。输入是2025代理数据，策略 `none`，预算500m³，候选169条。核查结果如下：

| 项目 | 实际运行状态 |
|---|---|
| 逐月水力及沉积 | 12/12完成 |
| 年末清淤前床层 | 7883.324298714338 m³（情景预测） |
| 年末厚度、体积表 | 793条物理管段 |
| 全网含淤/全清基准 | 4/4通过 |
| 单管段清淤复算 | 337/338通过 |
| 失败 | ML064，1.25倍负荷，连续性误差 -1.088%，超过绝对值1%门槛 |
| 正式动态综合排名 | 未生成 |
| 500m³组合清淤复算 | 未完成 |
| 下一年状态及新年度前端 | 未生成 |

状态文件 `runs/2026_scenario/job.json` 为 `failed_or_interrupted`，内层 `2026/priority_results/job.json` 为 `failed_candidates`。失败管段原报告与输入保存在 `2026/priority_results/hydraulics/2026/pipe_ML064/load_1.25/`。本次校验确认23个源码/模板哈希、输入及2025初始状态哈希与真实运行配置一致；2026沉积检查点的三个哈希均一致；342个基准/单管段指标缓存均保留。当前环境重新执行了 `--generate-only` 和Python语法编译检查，但没有重新求解SWMM，也没有在师兄电脑测试安装。

**遇到相同失败时：** 同一命令允许失败工况重试，成功工况可复用。若误差仍超1%，原版 V19 不会自动改为1秒步长；不要强行把 status 改成 ok、删除失败候选或放宽阈值。下一步应做匹配步长的含淤基准和清淤复算（优先试1秒），再评估是否需要统一重算并集成重试机制；本交接版未包含该修复。若需独立验证1秒工况，可以使用内层已生成的 `priority/run_priority.py` 的 `--routing-seconds 1`，另设全新输出目录（会重算该模块，不会自动更新V19年末状态或前端）。不能混用不同步长的基准/清淤结果来冒充最终排名。

只有外层 `job.json` 和内层排序任务均为 `completed`，且出现正式 `all_pipe_dynamic_priority.csv`、`equal_budget_hydraulic_comparison.csv`、`end_state_YYYY.npz` 和运行目录的 `frontend/index.html` 后，才能认定全链条完成。即便完成，也只是条件预测及水力模拟验证，不等于2026现场实测精度验证。2024、2025已完成的历史结果可直接用于展示。
