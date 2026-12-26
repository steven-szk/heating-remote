# 暖气遥控

舵机替你按 Drayton 面板的 SELECT，光敏传感器看红灯。在家用 Apple Home，在外面用 Telegram。

## 进度

- [x] 固件：校准版、WiFi + Telegram 版已编译通过，还没在实物上测试
- [ ] 固件：Apple Home 部分要装 HomeSpan 后再编译
- [ ] 支架：`cad/build.py` 已写好，还没在 SolidWorks 里运行

## 零件

- ESP32 DevKit（经典款，芯片写着 ESP32-WROOM-32）
- MG90S 舵机
- 光敏三极管（能感应红光的可见光型号，例如 TEPT5700）和 10kΩ 电阻
- 470µF 电容，耐压 10V 或以上
- 5V 2A USB 充电头、USB 线、杜邦线

接线见 [wiring.svg](wiring.svg)。

## 面板尺寸

| 位置 | 尺寸 |
|---|---|
| 宽 × 高 × 厚 | 15.2 × 9.0 × 2.7 cm |
| SELECT 中心 | 距顶 4.7 cm，距右 1.7 cm |
| 红灯中心 | 距顶 4.6 cm，距右约 5.25 cm |

## 支架（3D 打印）

由 `cad/build.py` 在 SolidWorks 2024 里生成，零件存到 `cad/solidworks/`，打印文件存到 `cad/stl/`。

| 零件 | 作用 | 打印方向 |
|---|---|---|
| clamp | 从面板右侧夹住上下边，装舵机 | 靠墙一面朝下，搭板下方加支撑 |
| finger | 按压臂，嵌在舵机单臂上 | 侧面平放，舵臂槽朝上，无支撑 |
| pad | 夹紧垫 | 螺丝窝朝上 |
| light_shroud | 红灯遮光套，单独贴在屏幕上 | 底座朝下 |

另需：M4×20 螺丝和螺母各 1，M2 螺丝，1mm 橡胶或泡棉垫，双面泡棉胶。螺丝拧到夹稳即可，不要压变形。

## 第一步：校准（不联网）

1. 用 Arduino IDE 打开 `heating_remote/heating_remote.ino`。
2. 开发板选 **ESP32 Dev Module**，Partition Scheme 选 **Minimal SPIFFS (1.9MB APP with OTA)**。
3. 上传，打开串口监视器，波特率 115200，结尾选"换行"。
4. 把传感器罩在红灯上，记下灯亮和灯灭时的 mV，据此改 `config.h` 里的 `LAMP_ON_MV` 和 `LAMP_OFF_MV`。
5. 先输入 `90`，装上按压臂，让它快要碰到 SELECT。再每次加一点角度，找到刚好按下的位置，填进 `SERVO_PRESS_DEG`。`SERVO_REST_DEG` 是完全松开的角度。
6. 重新上传，输入 `p` 试按，每次都应该正好换一档。

## 第二步：联网

1. 在 Arduino IDE 的库管理器里安装 **HomeSpan**。
2. 填写 `heating_remote/secrets.h`：WiFi 名和密码。没有这个文件就把 `secrets.example.h` 复制一份改名。它不会上传到 GitHub。
3. 在 Telegram 找 **@BotFather**，发 `/newbot`，把得到的 token 填进 `secrets.h`。
4. 把 `config.h` 里的 `CALIBRATE` 改成 `0`，上传。
5. 给你的机器人发任意一条消息，串口会打印你的 chat ID。填进 `TELEGRAM_OWNER`，再上传一次。

## 第三步：加到 Apple Home

"家庭"App → 添加配件 → 更多选项 → 选 Heating，配对码 `466-37-726`（HomeSpan 默认值）。提示"未经认证的配件"时选择仍然添加。

## 已知限制

- 红灯亮就算"开"，不区分 AUTO、ALL DAY 和 ON。
- 从 OFF 开到 ON 时，如果中途恰好漏按一次，而当时 ALL DAY 也亮灯，装置会停在 ALL DAY 并报告成功。校准时把按压力度调可靠就能避免。
- 家里断网或装置断电时无法遥控，面板保持原状。
