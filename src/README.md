# StillFrame F 复验方法

日常编辑可直接打开 [StillFrame.eprj3](../StillFrame/StillFrame.eprj3)。以下命令在 Frame-F 根目录运行，使用 Windows、Python 3.12、Pillow、ReportLab、微软雅黑、已加入 PATH 的 lceda-pro。请在新副本中操作，重建会写入同名设计文件。保留原始交付包用于比较。

1. data.py、layout.py 定义设计网络、封装和初始位置，handplace.json 保存手焊版的最终覆盖坐标，rtc.py、audio.py、light.py 定义各功能块。先运行 `py -B -X utf8 src/board.py`，脚本会调用 schematic.py 并写出工程。C71 的通道编号由组件 ID 解析，随本版原理图网表读回为 $6c15。重新生成后以原生导出为准，不手动替换通道前缀。
2. 运行 `py -B -X utf8 src/check_format.py StillFrame reports`。复制整个 StillFrame 文件夹到新的临时位置，运行 `py -B -X utf8 src/inspect_cli.py 临时位置/StillFrame/StillFrame.eprj3 reports`。CLI 在打开时可能回写副本。核对 reports/summary.json 和 DRC 详情，正常导出不表示 PCB 已连接。
3. 依次运行 `py -B -X utf8 src/guide.py`、`py -B -X utf8 src/preview.py "StillFrame/pcb/StillFrame F.epcb2" reports`、`py -B -X utf8 src/audit.py`、`py -B -X utf8 src/panel_check.py`。最后一项将厂商引脚表、触点与固定脚尺寸独立写成断言，若更换屏型号先重新核对规格书。
4. 焊盘间距检查使用本机 esc-pcb-layout 技能下的 scripts/check_layout.py，以 reports/layout.json 为输入，参数 `--out reports/placement_check.json`。接口净空检查可直接运行工程附带的 `py -B -X utf8 src/check_ports.py reports/ports.json --out reports/port_check.json`，输入含义见[规则](ports.md)。
5. 运行 `py -B -X utf8 src/fit.py` 生成原尺寸对位图，该图使用 F 版的矩形板及指定屏体尺寸。导出图纸缩放到 A4 横向时保持 100% 比例。

6. `py -B -X utf8 src/check_supplier.py` 核对两份网表、配单表与 src/catalog.json 中的采购数据快照，并用 src/registry.json 核对 52 个在线器件的封装名和显示字段。数据来自 eda.lib_Device.getByLcscIds 及 eda.lib_Footprint.get。复核时不要以在线库直接覆盖自建排座。同步更新供货属性和自定义封装时，再次确认引脚方向和焊盘尺寸。J4、J5 的 0.33 mm 焊盘宽度在原图 0.35 ±0.05 mm 范围内。
7. 运行 `py -B -X utf8 src/handcheck.py`，检查 87 颗手焊阻容的形状、焊盘中心距和外包矩形净距。手焊料号分组由 preview.py 按最终工程的立创编号生成。changes.csv 和 revision.json 是从 E 版到 F 版的一次性差异记录。

这些脚本用于复验本版原理图和顶面正交摆放的无布线 PCB。改变外形、屏幕、封装、层面或开始布线后，需要同步修改检查项。

8. 如需只查背光采样电阻，可运行 `py -B -X utf8 src/verify_online.py --r73`。也可运行 `py -B -X utf8 src/verify_online.py`，在独立的半离线会话中复查 52 个立创编号及其关联封装。命令不写入工程，也不会重命名或替换焊盘。目录变更或网络故障会让复查中止，交付时使用的记录保存在 src/catalog.json 与 src/registry.json 中。reports/R73.json 是换料时读回的器件及封装信息。
