# StillFrame F · F1C200S 桌面电子相框

**[打开嘉立创 EDA 专业版工程](StillFrame/StillFrame.eprj3)**　请整体保留 StillFrame 文件夹。F 版采用 EP5006S-DCT 参考设计，保留 5 英寸 800 × 480、触摸、TF 启动、光感、时钟、按键和单声道音频。完成了原理图及布局，尚未布线，不可直接打样。

[PCB 交互预览](reports/board.html) · [七页原理图](reports/schematic.html) · [原尺寸对位图](reports/fit.pdf) · [原生分层图](reports/board.pdf) · [接口核对表](reports/panel-check.csv) · [工程 BOM](reports/BOM.csv) · [嘉立创合并 BOM](reports/JLC-BOM.csv) · [立创配单](reports/LCSC-order.csv)

## F 版变更与复核

- **R73**　换用国巨 [RC0603FR-074R53L（C482861）](https://item.szlcsc.com/490722.html)。嘉立创 CLI 的器件记录为 0603、4.53 Ω、±1%、100 mW、75 V、±200 ppm/℃。原位号、采样阻值和手焊焊盘保留。料号可查询，尚未确认国内零售现货。备料时按立创编号及完整型号核实库存。
- **封装名称**　E 版的 ATTRMATCHCODE 两组共涉及 33 个位号。按立创编号查询器件及其关联封装，将库封装名称同步至原理图、PCB 和 BOM。项目保留本地焊盘图形、坐标、脚号和安装方向。命名与库一致并不代表本地图形与在线库逐点相同。尤其应保留 J4、J5 的屏端编号、J7 的固定脚及加长的 0603 焊盘。U1 的目录封装标题含 EP6.75，板上中心铜焊盘沿用 6.70 × 6.70 mm，量产前需按全志封装图和钢网工艺核实。
- **检查结果**　两版均通过嘉立创 CLI 打开副本回读。原理图检查由两组警告变为零错误、零警告，检查规则保持开启。134 个器件都保留在 BOM。对比 E 版，所有位号的位置及旋转角度、467 个电气焊盘和 8 个机械孔几何、各脚网络均一致。PCB 上更新了版本丝印、封装与采购属性，并把 C71 通道编号同步为原理图读回值，未布线。

[33 个警告位号与 R73 对照表](reports/changes.csv) · [52 个 CLI 料号及库封装记录](reports/catalog-check.csv) · [版本复核](reports/revision.json) · [R73 查询记录](reports/R73.json)

## 0603 手焊定位

打开[手焊定位图](reports/board.html)，在「0603 手焊」菜单选择料号，黄色框会标出全部装配位置。例如，选择 [C14663](https://www.lcsc.com/product-detail/C14663.html) 会显示 25 颗 100 nF 电容。点击「定位」可放大，点击「同料高亮」返回整组。图中可以按位号、料号、数值或网络检索。密集区域的位号以装配图为准。

本版沿用 E 版的英制 0603（公制 1608，约 1.6 × 0.8 mm）加长手焊焊盘。合计 87 颗 0603 阻容，22 种料号。指示灯 D1 保留原有 0603 有极性封装，1 脚为阴极。

| 类别 | 数量 | 单焊盘长 × 宽 | 焊盘中心距 | 内侧间距 |
|---|---:|---:|---:|---:|
| R0603 | 42 | 0.975 × 0.950 mm | 1.825 mm | 0.850 mm |
| C0603 | 45 | 1.075 × 0.950 mm | 1.725 mm | 0.650 mm |

矩形焊盘的尺寸和位置参考 KiCad 的[手焊电阻](https://raw.githubusercontent.com/KiCad/kicad-footprints/master/Resistor_SMD.pretty/R_0603_1608Metric_Pad0.98x0.95mm_HandSolder.kicad_mod)与[手焊电容](https://raw.githubusercontent.com/KiCad/kicad-footprints/master/Capacitor_SMD.pretty/C_0603_1608Metric_Pad1.08x0.95mm_HandSolder.kicad_mod)。总跨度均为 2.80 mm，元件居中时两端各约有 0.60 mm 焊盘露出，便于烙铁接触。

- **保留大封装**　10 µF 和 22 µF 的 13 颗电容继续用 0805，背光 C72 继续用 1206、2.2 µF、50 V，以保留原来的直流偏压与耐压设计。C72 的本地封装名统一为 C1206，焊盘尺寸和物料不变。保护器件、电感、晶体、芯片和接口均按原规格。U1 是带底部散热焊盘的 QFN88，建议钢网配合回流焊或热风返修设备，J4、J5 仍为 0.5 mm 间距。
- **关键料号**　R3、R4 分别使用 91 kΩ 和 21 kΩ 的 0.1% 薄膜电阻。C35、C36 为 18 pF，C3、C6、C51 为 22 pF，均采用 C0G ±5%。
- **布局**　主控和全部外部接口位置与 E 版一致。将元件本体和本件焊盘取外包矩形，不同器件之间最小标称间距约 0.50 mm。此值不涵盖同器件内部焊盘、丝印、焊锡堆积、工具外形与制造偏差。C11–C23 的电源侧焊盘到最近同网主控电源脚中心距为 1.54–2.44 mm。这些是平面直线距离，后续仍需控制走线长度与回流路径。

[87 颗手焊定位与间距](reports/hand-solder.csv) · [174 个阻容焊盘的工程回读结果](reports/handcheck.json) · [版本差异](reports/revision.json)

![元件面与引脚](reports/assembly.png)

## 屏幕采购

[亦亚徽 EP5006S 产品页](https://www.eya-display.com/ep5006s/)的样品入口指向[淘宝店铺](https://shop71431219.taobao.com/)。店内可用「5寸 TFT 液晶屏 LCD 模组 800*480 通用 RGB 接口 40PIN」搜索，选 **EP5006S-DCT**，后缀 -D 是裸屏，-DRT 是电阻触摸版。设计采用 40 针 RGB、独立 6 针 GT911 电容触摸和 6 串 3 并白光背光。

**50 元是预算目标。** [该淘宝店商品的第三方索引](https://tao.hooos.com/goods_2WBo75eIotgVKD4WRoUaavFDtD-ZWRNNbuAOBnkq88H9.html)显示整条多规格商品原价 48 元、促销 15 元，未单列电容版成交价。淘宝店及 1688 搜索均要求登录，未取得电容版单片现价、库存和发货批次，也未下单。屏体为外购物料，不占用板载 C 码。

[卖家电容版正面图](https://img.alicdn.com/i3/730597111/O1CN01uJHlPd22OtYpfiuBq_!!730597111.jpg)的六针丝印和[背面图](https://img.alicdn.com/i4/730597111/O1CN01SbEg2O22OtYpfpU0o_!!730597111.jpg)的露铜方向与[正晶浩同型号规格书第 4 至 8 页](https://28392816.s21i.faiusr.com/61/ABUIABA9GAAg9d-BtgYonq6XLQ.pdf#page=4)相符。亦亚徽和正晶浩是不同资料来源。F 版以该规格书的总成图 v0.0 和 CTP50066 为准，照片不能确认实物批次。下单前可用以下文字核对，尤其确认背光和两条排线相对位置。

> 请报 1 片 EP5006S-DCT 含 GT911 电容触摸的价格。需要 ST7265，800 × 480 RGB 40P，触摸 6P，均为 0.5 mm。正视屏幕，左侧显示排线正面露铜，右侧触摸排线背面露铜，中心距 62.73 mm。触摸从 1 脚开始为 RST、VCC、GND、INT、SDA、SCL，I/O 与 VCC 同电平。背光 6 串 3 并、45 mA。请提供在售批次总成图和接口页，并确认 3.2 V 逻辑电源可用。

## 两条排线的机械基准

主板 112 × 68 mm 居中安装，屏幕外形 120.70 × 75.80 mm，总成厚 4.15 ±0.10 mm，不含胶。左右各内收 4.35 mm。正视屏幕，两尾朝下。沿水平轴翻到背面，左右不变，PCB 元件面向后盖。屏幕下边对应 PCB 图上边，排线折返后从图上方向内插入。**两座均按屏尾顺序从左起编号**，右侧触摸座的露铜面朝向 PCB。自动替换库封装时务必逐脚核对，尤其是 J5 的方向。

| 项目 | J4 显示 | J5 触摸 |
|---|---|---|
| 插座 | [虹成 C19273956 上接](https://item.szlcsc.com/20558506.html) | [虹成 C19273959 下接](https://item.szlcsc.com/20558509.html) |
| 料号 | HC-FPC-0.5-40P-CSH20 | HC-FPC-0.5-6P-CXH20 |
| 尾线中心距屏左 | 26.21 + 20.50 ÷ 2 = 36.46 mm | 120.70 − 21.51 = 99.19 mm |
| 尾端宽 / 伸出屏下沿 | 20.50 / 48.95 mm | 3.50 / 50.60 mm |
| PCB 封装原点，左下为零 | (32.11, 63.25) mm | (94.84, 63.85) mm |
| 折返后露铜面 | 背离 PCB | 朝向 PCB |
| 左端第 1 脚 | LED− | RST |

[40P 厂图](https://atta.szlcsc.com/upload/public/pdf/source/20250603/BD0879D0988176E7FBAFCA0243FCE35F.pdf) 与 [6P 厂图](https://atta.szlcsc.com/upload/public/pdf/source/20250603/AF9708D69CCF77E4AA7664D88EF6F4F5.pdf) 要求补强段至少 4 mm，导电段至少 3 mm，尾厚 0.30 ±0.03 mm。按屏图逐项核对，收样后实测厚度和锁扣夹持。焊盘节距 0.50 mm，长度 1.80 mm，宽度在图纸 0.35 ±0.05 mm 范围内取 0.33 mm，最小间隙 0.17 mm。侧翼焊盘 2.50 × 2.80 mm，中心和最外信号脚相差 X 1.95、Y 2.04 mm。

[A4 对位图](reports/fit.pdf)按 100% 实际尺寸横向打印，用 50 mm 校准线核实比例。预估两插口闭锁前沿距板边约 0.81 mm。未提供机壳尺寸，折返余量、上方插拔高度、模组背胶、锁扣行程与背板绝缘需试装。避免弯折触控芯片所在区和补强片。

## 原理图调整

- **J4**　1 经 R73 回地，2 接背光升压，3、29、36 接地，4 接 V3V20。5–12、13–20、21–28 分别为红、绿、蓝。每色最低两位接地，PD0–5、6–11、12–17 分别驱动蓝、绿、红的高六位。30 为经 R19 的 DCLK，31 DISP 由 PC3 控制，32–34 为 HSYNC、VSYNC、DE。35 与电阻触摸专用 37–40 悬空。依据屏手册第 7、8 页，联调起点为 25 MHz、水平总周期 816、垂直总行数 512，约 59.84 Hz。同步极性和 DCLK 极性按手册负极性配置，实际采样沿需验证。
- **J5**　采用 GT911，沿用 D 版针序。1 为 PC2 低有效复位，R21 为 10 kΩ 上拉。2 接 V3V20，3 接地，4 为 PE10 双向选址和中断，5 为 PE12 SDA，6 为 PE11 SCL。依据 [GT911 手册第 7、11、12 页](https://www.waveshare.net/w/upload/e/eb/GT911.pdf#page=11)，复位时 INT 低选 7 位地址 0x5D，完成同步后转中断输入。RTC 为 0x51。R16、R17 为 2.2 kΩ，确认模组上拉和 I/O 电平后决定是否装配。
- **共用供电**　[ST7265 规格第 68 页](https://www.cdtech-display.com/wp-content/uploads/2024/11/ST7265_V1.0.pdf#page=68)推荐下限 3.1 V，模组与触控图标注上限 3.3 V。U3 用 91 kΩ / 21 kΩ、±0.1% 的 [C326721](https://item.szlcsc.com/306815.html) 和 [C2828630](https://item.szlcsc.com/2977099.html)，典型为 0.6 × (1 + 91 / 21) = 3.20 V。按 [SY8088AAC](https://us1.silergy.com/download/downloadFile?ftype=note&id=3743&type=product) 25℃ 反馈范围及电阻初始公差推算约 3.131–3.269 V，静态单侧仅约 31 mV 裕量。温漂、压降、启动和负载瞬态尚未实测。须在屏端验证 3.10–3.30 V，并检查主控、TF、USB、RTC 与无线扩展口。
- **背光**　屏图为 18 颗 LED，6 串 3 并，16.2–19.8 V，典型 45 mA，限制在 60 mA 以内。[TPS61165](https://www.ti.com/lit/ds/symlink/tps61165.pdf) 配 4.53 Ω 的 R73，按 200 mV 估算满亮约 44.2 mA。LED− 不能直接短接地。恒流驱动组位于 J4 背光脚附近。
- **其他接口**　J1 USB-C 位于左边，5 V 供电，无 PD 升压。底边依次为 J3 调试、J2 自弹 TF、J6 可选 UART2 和 J7 侧插 JST SH 1.0。J3、J6 是靠边直针，需预留顶部空间。右侧四按键间距 14 mm。J7.1 为 SPK+，J7.2 为 SPK−，接 8 Ω 2 W 单只扬声器，两端都不能接地。[8002A 手册](https://datasheet.lcsc.com/lcsc/1912111437_IDCHIP-8002A_C329448.pdf)第 3 脚脚表与图 3 有出入，按图 3 接 BYP，打样前仍需厂商确认。

## BOM 和验证

| 文件 | 用途 |
|---|---|
| [工程 BOM](reports/BOM.csv) | 按图面标注、型号与装配说明分 57 行。8 颗 IC 和 D9 的美元估算沿用先前版本，未重新询价 |
| [嘉立创合并 BOM](reports/JLC-BOM.csv) | 按 52 个立创 C 码合并 134 个板上位号，列有位号、数量、厂家型号、品牌、封装和 LCSC Part # |
| [立创配单](reports/LCSC-order.csv) | 每行一个 C 码与单板用量，含预留的 J6。未向商城提交订单 |
| [逐位号料号检查](reports/supplier-check.csv) | 对照采购目录、原理图与 PCB 导出。末列为原生 ATTRMATCHCODE 检查结果，空白表示未报该警告 |
| [屏幕与另购件](reports/accessories.csv) | 屏体、扬声器线束、电池、卡等另购，线端件另列，不重复购买板上排座 |
| [坐标](reports/position.csv) · [逐脚网络](reports/pins.csv) | 仅供设计核对，不能直接作为生产下单依据 |

[原生 CLI 回读](reports/summary.json)和[格式复核](reports/format.json)已覆盖 7 页原理图、原理图配置和 PCB。134 个器件、467 个电气焊盘、98 网，两份网表无差异，26 个焊盘有意悬空。[原理图检查](reports/sch_drc.json)无错误和警告。已逐件比较两侧供应商编号、制造商、制造商型号、库值与目录封装，未发现采购字段差异。自建符号和封装仍需人工复核，尤其排座的脚序、定位孔与功放。未禁用任何检查。

[PCB DRC](reports/pcb_drc.json)未通过，441 条均为 No Connection，逐一对应设计网络内的 441 个焊盘。[布局](reports/placement_check.json)与[13 处接口和操作区](reports/port_check.json)二维复核通过。[独立检查](reports/audit.json)确认零走线、零过孔、零铺铜。保持工程飞线，没有生成生产文件或固件。板壳、上电、显示、触控和信号完整性尚未实测。

[生成和复验方法](src/README.md)
