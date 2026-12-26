# Heating Remote · 暖气遥控

**给老式暖气面板装一根"机械手指"：不拆面板、不动电线，就能用手机开关暖气。**

*A non-invasive smart add-on for an old Drayton heating programmer. An ESP32 presses the SELECT button with a servo, reads the red indicator with a light sensor, and works with Apple Home on your home WiFi and with Telegram when you are out. No rewiring.*

<img src="cad/assembly.png" width="420" alt="支架装配图：橙色夹架夹在面板右侧，蓝色舵机带动绿色按压臂，黑色遮光套罩住红灯">

## 为什么做这个

很多英国的房子还在用这种老式暖气面板：要开暖气，得走到面板前按三下 SELECT；出门忘了关，就只能让它一直烧。换智能温控器要动接线，租房时不方便。

这个项目换了个思路：面板原样不动，让一个小装置替你按按钮，再看红灯确认有没有按成功。

## 功能

- **在家**：Apple Home 里显示为一个开关，不需要网关或 HomePod
- **在外面**：用 Telegram 查状态、打开、关闭，只听你一个人的账号
- **状态是真实的**：读的是面板上的红灯，有人手动按过也会更新
- **随时能手动**：按压臂平时抬起，不挡 SELECT

> **当前进度**：固件已编译通过，支架已在 SolidWorks 里做过装配和干涉检查。**还没有在实物上测试过**，尺寸和角度可能需要微调。

## 工作原理

面板上的 SELECT 每按一下换一档：

```
OFF → AUTO → ALL DAY → ON → OFF …
```

AUTO 和 ALL DAY 时红灯可能亮也可能灭，所以"按到灯亮为止"并不可靠。但 OFF 时灯一定灭、ON 时一定亮，因此**按一下后灯由亮变灭，就说明刚好回到了 OFF**：

- **关**：一直按，直到灯由亮变灭
- **开**：先确认在 OFF，再按三下到 ON，最后检查灯是否亮
- **出错**：按到上限还没成功就停下，并报告失败

这套逻辑在 [`panel_logic.h`](heating_remote/panel_logic.h) 里，不含任何硬件代码。

## 需要的零件

| 零件 | 说明 |
|---|---|
| ESP32 DevKit | 经典款，芯片写着 ESP32-WROOM-32 |
| MG90S 舵机 | 带单臂舵盘和自带螺丝 |
| 光敏三极管 + 10kΩ 电阻 | 能感应红光的可见光型号，例如 TEPT5700 |
| 470µF 电容 | 耐压 10V 或以上 |
| 5V 2A USB 充电头和线 | 线长超过 3 米时选 20–22AWG 的粗线 |
| M4×20 螺丝和螺母、M2 螺丝 | 夹紧和固定舵机 |
| 1mm 橡胶或泡棉垫、双面泡棉胶 | 保护面板，贴遮光套 |

## 接线

![接线图](wiring.svg)

## 3D 打印支架

打印文件在 [`cad/stl/`](cad/stl)，SolidWorks 2024 源文件在 [`cad/solidworks/`](cad/solidworks)。

| 文件 | 作用 | 打印方向 |
|---|---|---|
| `clamp.STL` | 从右侧夹住面板，装舵机 | 靠墙一面朝下，正面搭板下方加支撑 |
| `finger.STL` | 按压臂，嵌在舵机单臂上 | 侧面平放，舵臂槽朝上，不用支撑 |
| `pad.STL` | 夹紧垫，防止螺丝压伤面板 | 螺丝窝朝上 |
| `light_shroud.STL` | 红灯遮光套，单独贴在面板上 | 底座朝下 |

支架按这些尺寸设计，你的面板不同就改 [`cad/build.py`](cad/build.py) 开头的数字：

| 位置 | 尺寸 |
|---|---|
| 面板 宽 × 高 × 厚 | 15.2 × 9.0 × 2.7 cm |
| SELECT 中心 | 距顶 4.7 cm，距右 1.7 cm |
| 红灯中心 | 距顶 4.6 cm，距右约 5.25 cm |

重新生成需要 Windows、SolidWorks 2024 和 Python 的 `pywin32`：

```
python cad/build.py       # 生成零件和 STL
python cad/assemble.py    # 装配，检查按压臂从按下到抬起有没有干涉
```

## 安装步骤

### 1. 校准（不联网）

1. 用 Arduino IDE 打开 `heating_remote/heating_remote.ino`，安装 ESP32 开发板支持（用 3.3.7 编译过）。
2. 把 `secrets.example.h` 复制一份，改名为 `secrets.h`。
3. 开发板选 **ESP32 Dev Module**，Partition Scheme 选 **Minimal SPIFFS (1.9MB APP with OTA)**。
4. 上传，打开串口监视器，波特率 115200，结尾选"换行"。
5. 把传感器罩在红灯上，记下灯亮和灯灭时的 mV，据此改 `config.h` 里的 `LAMP_ON_MV` 和 `LAMP_OFF_MV`。
6. 先输入 `90`，再装上按压臂，让它快要碰到 SELECT。每次加一点角度，找到刚好按下的位置，填进 `SERVO_PRESS_DEG`。如果它往反方向转，就每次减一点，并把 `SERVO_REST_DEG` 改成比按下角度大 90 左右。
7. 重新上传，输入 `p` 试按，每次都应该正好换一档。

### 2. 联网

1. 在库管理器里安装 **HomeSpan**（用 2.1.8 编译过）。
2. 在 `secrets.h` 里填 WiFi 名和密码，必须是 2.4GHz 网络。
3. 在 Telegram 找 **@BotFather**，发 `/newbot`，把得到的 token 填进 `secrets.h`。
4. 把 `config.h` 里的 `CALIBRATE` 改成 `0`，上传。
5. 给你的机器人发任意一条消息，串口会打印你的 chat ID。填进 `TELEGRAM_OWNER`，再上传一次。

### 3. 加到 Apple Home

"家庭"App → 添加配件 → 更多选项 → 选 Heating，配对码 `466-37-726`（HomeSpan 默认值）。提示"未经认证的配件"时，选择仍然添加。

## 安全

- **不要拆开暖气面板**，里面可能有 230V 市电。这个装置只碰外壳和按钮，也不从面板取电。
- 夹紧螺丝拧到不晃就行，不要把外壳压变形。
- `secrets.h` 里有 WiFi 密码和 Telegram token，已被 Git 忽略，不要上传。

## 已知限制

- 红灯亮就算"开"，不区分 AUTO、ALL DAY 和 ON。
- 红灯只表示面板在要求供暖，不代表锅炉此刻一定在烧。
- 从 OFF 开到 ON 时，如果中途恰好漏按一次，而当时 ALL DAY 也亮灯，装置会停在 ALL DAY 并报告成功。校准时把按压力度调可靠就能避免。
- 家里断网或装置断电时无法遥控，面板保持原状。
- 没有 HomePod 或 Apple TV 时，Apple Home 只能在家里的 WiFi 下使用。

## 文件结构

```
heating_remote/   ESP32 固件（Arduino）
cad/              SolidWorks 建模脚本、源文件和 STL
wiring.svg        接线图
```

本项目与 Drayton、Apple、Telegram 没有关联。
