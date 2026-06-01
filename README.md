# Mouser

轻量级、免账号登录的罗技鼠标按键重映射工具。

无需安装 Logitech G Hub / Options+，即可对罗技鼠标侧键进行自定义映射。

## 功能

- **按键重映射** - 将鼠标侧键映射为任意快捷键、鼠标操作或程序启动
- **按应用切换** - 根据当前前台应用自动切换配置
- **手势识别** - 按住按钮 + 方向滑动触发动作，支持轨迹绘制手势
- **灵敏度调整** - 按配置文件设置不同鼠标速度
- **滚动自定义** - 反转滚动方向、调整滚动速度
- **Web 配置界面** - 通过浏览器可视化管理所有设置
- **系统托盘** - 后台静默运行，托盘快捷操作

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动
python run.py
```

启动后：
- 系统托盘出现 Mouser 图标
- 右键图标可打开设置、启停映射
- 浏览器访问 http://127.0.0.1:9876 进行配置

## 配置文件

配置文件存放在 `configs/` 目录，格式为 YAML：

```yaml
profile:
  name: Default
buttons:
  xbutton1:
    action: key
    key: ctrl+z
  xbutton2:
    action: key
    key: ctrl+y
gestures:
  activation_button: xbutton1
  direction_threshold: 50
  directions:
    up: { action: key, key: ctrl+t }
    down: { action: key, key: ctrl+w }
applications:
  - process: photoshop.exe
```

### 动作类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `key` | 模拟按键 | `ctrl+z`, `alt+f4`, `f5` |
| `mouse` | 鼠标点击 | `left_click`, `right_click`, `middle_click` |
| `media` | 媒体控制 | `play_pause`, `next`, `volume_up`, `mute` |
| `launch` | 启动程序 | `C:/Program Files/app.exe` |
| `disabled` | 禁用按钮 | - |

## 支持设备

所有带侧键的罗技鼠标：MX Master 系列、MX Anywhere、G502、G Pro 等。

## 技术架构

- Windows `WH_MOUSE_LL` 底层钩子拦截鼠标事件
- `pynput` 模拟键盘/鼠标输出
- FastAPI + 原生 HTML/JS 前端提供 Web UI
- `pystray` 系统托盘
- $1 Unistroke Recognizer 轨迹手势识别

## 运行要求

- Windows 10/11
- Python 3.10+
