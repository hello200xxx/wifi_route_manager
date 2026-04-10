# WiFi Route Manager

用于在 Windows 上后台监控默认路由；当系统同时出现两条默认路由，且其中一条网关为 `10.20.22.1` 时，自动删除这条错误路由。

## 功能

- 持续监控 IPv4 默认路由
- 仅在默认路由数量为 2 且命中坏网关时执行删除
- 删除目标固定为 `10.20.22.1`
- UTF-8 / GBK / OEM 输出自动解码
- 日志滚动写入 `logs\\wifi_route_manager.log`
- 支持前台调试、单次执行、后台常驻
- 支持测试模式，不读取系统路由也能验证规则
- 支持创建启动文件夹快捷方式
- 支持托盘模式（依赖 `pystray` 与 `Pillow`）

## 快速开始

1. 安装 Python 3.11+
2. 安装依赖：`pip install -r requirements.txt`
3. 启动：`python main.py --debug`

## 启动模式

- `python main.py --debug`：前台调试日志
- `python main.py --once`：执行一次检测与修复
- `python main.py --tray`：后台托盘模式
- `python main.py --once --dry-run`：命中删除条件时只记录，不实际删除
- `python main.py --once --sample-route-file samples\\dual_with_bad_route.txt`：使用样本路由测试

## 路由规则

- 默认路由只有 1 条：不处理
- 默认路由正好 2 条，且包含 `10.20.22.1`：删除 `10.20.22.1`
- 默认路由正好 2 条，但不包含 `10.20.22.1`：不处理
- 默认路由超过 2 条：不处理，只记录异常状态

## 测试模式

- `samples\\dual_with_bad_route.txt`：模拟双默认路由且包含坏路由
- `samples\\single_route.txt`：模拟只有一条默认路由
- 当传入 `--sample-route-file` 时，程序不会读取真实系统路由，也不会真的执行删除

## 注意

- 删除默认路由通常需要管理员权限
- 若未安装托盘依赖，`--tray` 会回退为前台监控模式
