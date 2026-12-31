# StillFrame F 复验方法

日常编辑直接打开 [StillFrame.eprj3](../StillFrame/StillFrame.eprj3)，保留同目录下的 sch 和 pcb。下列命令在 Frame-F 目录执行，使用 Windows、Python 3.12、Pillow、ReportLab、微软雅黑和 PATH 中的 lceda-pro。

## 当前缩板版

以 [StillFrame.eprj3](../StillFrame/StillFrame.eprj3) 和同目录下的 PCB 为准。主板为 99.8 × 68 mm，已布线。最新位置见[坐标表](../reports/position.csv)，屏幕及安装孔见[对位图](../reports/fit.pdf)。可在副本执行下文的格式和 CLI 复验，并使用 check_ports.py 与 fit.py 核对接口和排线。

旧版 board.py、audit.py、preview.py 和 placement_native.json 针对早期未布线布局。请勿对当前工程运行旧版重建命令，避免用 112 mm 版本覆盖已布线的主板。以下内容保留用于追溯当时的库元件与布局数据。

## 早期设计和库数据

- data.py、rtc.py、audio.py、light.py 保存物料及电气功能定义。pinmap.json 把屏端序号及旧固定片序号映射到库引脚。尤其注意 J5 屏 1 对座 6。装配和采购以工程及报告中的库编号为准。
- library.zip 中按立创编号保存的 JSON 来自 eda.lib_Device.getByLcscIds、eda.lib_Symbol.getDocumentSource、eda.lib_Footprint.getDocumentSource。placed.json 保存 eda.sch_PrimitiveComponent.create 实放的器件、符号与封装文档。pcb.json 保存 eda.pcb_PrimitiveComponent.create 返回的 134 个实例 ID 及保存后的记录。库内原始坐标是首次放置值。最终位置与角度见 placement_native.json。
- vendor.py 读取实放文档。原理图和 PCB 嵌入同一套来源标识、器件和关联资源。J3 的旧版库记录缺少 4.1 所需的 7 个字段，导出时只补两个 ATTR 的 bold、italic 为 false 和三个 PAD 的 padLen 为 0。源记录保留在压缩包中。
- schematic.py 和 sch_peripherals.py 根据实际库脚位置连接七页原理图。layout.py 从库图元计算焊盘位置和外形。board.py 同步原理图唯一 ID、通道编号和网络，保留库封装、板框与板级标识。重复构建会覆盖同名图纸。手工改图后需先同步脚本或备份。
- [changes.csv](../reports/changes.csv) 和 [revision.json](../reports/revision.json) 是本次对 Git 基线 c1479e5 的比较记录。坐标以板框左下为原点，单位 mm，正角度为顶视逆时针。库零度方向或原点变化会影响坐标和角度。对位以焊盘和接口朝向为准。

## 早期布局复核步骤

1. 仅需重建时运行 `py -B -X utf8 src/board.py`。工程已有的索引和原理图配置保留。常规查图与检查无需重建。
2. 运行 `py -B -X utf8 src/check_format.py StillFrame reports`。把整个 StillFrame 目录复制到临时位置，运行 `py -B -X utf8 src/inspect_cli.py 临时位置/StillFrame/StillFrame.eprj3 reports`。CLI 打开时可能回写副本。检查 reports/summary.json 和原始 DRC 详情。工具能打开工程与 PCB 的 DRC 是否通过是两项独立检查。
3. 按顺序运行下列命令。audit.py 核对全部焊盘与原生 DRC，列出 441 个未连接焊盘和 J5 的五对内部间距。脚本通过仅表示当前检查结果与记录一致。

```powershell
py -B -X utf8 src/guide.py
py -B -X utf8 src/preview.py "StillFrame/pcb/StillFrame F.epcb2" reports
py -B -X utf8 src/audit.py
py -B -X utf8 src/panel_check.py
py -B -X utf8 src/check_supplier.py
py -B -X utf8 src/handcheck.py
```

4. 使用 esc-pcb-layout 技能目录下的 scripts/check_layout.py，参数为 `reports/layout.json --out reports/placement_check.json`。0.152 mm 阈值下间距问题应为零。J5 使用 C5691131，五对相邻触点的净距见 [J5-spacing.csv](../reports/J5-spacing.csv)。接口检查运行 `py -B -X utf8 src/check_ports.py reports/ports.json --out reports/port_check.json`。输入见[接口检查规则](ports.md)。
5. 用装有 ReportLab 的 Python 运行 `src/fit.py`。A4 横向打印用 100% 比例，按页上 50 mm 刻度校核。机械干涉及锁扣夹持需实物验证。
6. 可选在线核对命令为 `py -B -X utf8 src/verify_online.py`，加 `--r73` 只查 C482861。该脚本使用单独的半离线会话，按库标识、型号、属性及图元核对快照，联网查询不覆盖工程。库内容变更后需重新确认器件适配。

以上检查针对 F 版的元器件面正交放置和未布线状态。更换型号或开始布线后需同步调整检查依据。
