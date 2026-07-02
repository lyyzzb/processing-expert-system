# -*- coding: utf-8 -*-
"""
磨矿专家系统 - 主程序
包含实时数据显示和曲线图界面
"""

import sys
import os
import threading
import time
import tkinter as tk
from tkinter import ttk

# 设置 matplotlib 后端为 TkAgg
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.font_manager as fm

# 导入自定义模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.data_acquisition.sensor_simulator import SensorSimulator
from src.expert_control.rule_engine import RuleEngine

import yaml


class GrindingExpertSystem:
    """磨矿专家系统主界面类"""

    def __init__(self, root):
        """
        初始化主界面

        Args:
            root: Tkinter 根窗口
        """
        self.root = root
        self.running = True  # 系统运行标志

        # 加载配置
        self.config = self._load_config()
        ui_config = self.config['ui']
        self.max_data_points = ui_config['max_data_points']
        self.chart_refresh_interval = ui_config['chart_refresh_interval']
        self.control_cycle = ui_config['control_cycle']

        # 设置窗口
        self.root.title(ui_config['window_title'])
        self.root.geometry("1000x700")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 初始化传感器模拟器和规则引擎
        self.sensor = SensorSimulator()
        self.rule_engine = RuleEngine()

        # 数据存储（用于图表绘制）
        self.time_data = []          # 时间数据（秒）
        self.power_data = []         # 功率数据
        self.feed_rate_data = []     # 给矿量数据
        self.concentration_data = [] # 浓度数据
        self.water_rate_data = []    # 补水量数据

        # 当前显示值
        self.current_power = 0.0
        self.current_sound = 0.0
        self.current_concentration = 0.0
        self.current_feed_rate = self.sensor.feed_rate
        self.current_water_rate = self.sensor.water_rate
        self.current_action = "系统初始化中..."

        # 当前时间（秒）
        self.elapsed_time = 0

        # 控制模式：'auto' 自动，'manual' 手动
        self.control_mode = 'auto'

        # 锁，用于线程安全地访问数据
        self.data_lock = threading.Lock()

        # 构建界面
        self._build_ui()

        # 启动控制循环线程（后台线程）
        self.control_thread = threading.Thread(target=self._control_loop, daemon=True)
        self.control_thread.start()

        # 启动图表刷新（使用 root.after，在主线程中更新）
        self._schedule_chart_update()

        print("[主程序] 磨矿专家系统启动完成")

    def _load_config(self):
        """
        加载配置文件

        Returns:
            dict: 配置字典
        """
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.yaml')
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _build_ui(self):
        """构建用户界面"""
        # ===== 顶部信息区 =====
        info_frame = ttk.LabelFrame(self.root, text="实时数据", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)

        # 第一行：功率、磨音、给矿量
        info_row1 = ttk.Frame(info_frame)
        info_row1.pack(fill=tk.X, pady=5)

        # 功率标签
        ttk.Label(info_row1, text="磨机功率：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=10)
        self.power_label = ttk.Label(info_row1, text="0.00 kW", font=("Microsoft YaHei", 14, "bold"), foreground="red")
        self.power_label.pack(side=tk.LEFT, padx=10)

        # 磨音标签
        ttk.Label(info_row1, text="磨音：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=20)
        self.sound_label = ttk.Label(info_row1, text="0.00 dB", font=("Microsoft YaHei", 14, "bold"), foreground="orange")
        self.sound_label.pack(side=tk.LEFT, padx=10)

        # 给矿量标签
        ttk.Label(info_row1, text="给矿量：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=20)
        self.feed_label = ttk.Label(info_row1, text="0.00 t/h", font=("Microsoft YaHei", 14, "bold"), foreground="blue")
        self.feed_label.pack(side=tk.LEFT, padx=10)

        # 浓度标签
        ttk.Label(info_row1, text="浓度：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=20)
        self.concentration_label = ttk.Label(info_row1, text="0.00 %", font=("Microsoft YaHei", 14, "bold"), foreground="purple")
        self.concentration_label.pack(side=tk.LEFT, padx=10)

        # 补水量标签
        ttk.Label(info_row1, text="补水量：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=20)
        self.water_label = ttk.Label(info_row1, text="0.00 m³/h", font=("Microsoft YaHei", 14, "bold"), foreground="teal")
        self.water_label.pack(side=tk.LEFT, padx=10)

        # 第二行：控制指令
        info_row2 = ttk.Frame(info_frame)
        info_row2.pack(fill=tk.X, pady=5)

        ttk.Label(info_row2, text="当前控制指令：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=10)
        self.action_label = ttk.Label(info_row2, text="系统初始化中...", font=("Microsoft YaHei", 13, "bold"), foreground="green")
        self.action_label.pack(side=tk.LEFT, padx=10)

        # 运行时间
        ttk.Label(info_row2, text="运行时间：", font=("Microsoft YaHei", 12)).pack(side=tk.RIGHT, padx=10)
        self.time_label = ttk.Label(info_row2, text="0 秒", font=("Microsoft YaHei", 12))
        self.time_label.pack(side=tk.RIGHT, padx=10)

        # ===== 手动控制区 =====
        control_frame = ttk.LabelFrame(self.root, text="模式控制", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        # 模式切换按钮
        ttk.Label(control_frame, text="模式：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=10)
        self.auto_button = ttk.Button(control_frame, text="自动", command=self._set_auto_mode, width=10)
        self.auto_button.pack(side=tk.LEFT, padx=5)
        self.manual_button = ttk.Button(control_frame, text="手动", command=self._set_manual_mode, width=10)
        self.manual_button.pack(side=tk.LEFT, padx=5)

        # 功率输入框
        ttk.Label(control_frame, text="手动功率：", font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT, padx=(30, 5))
        self.power_entry_var = tk.StringVar(value="1350")
        self.power_entry = ttk.Entry(control_frame, textvariable=self.power_entry_var, width=10, font=("Microsoft YaHei", 12))
        self.power_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(control_frame, text="kW", font=("Microsoft YaHei", 12)).pack(side=tk.LEFT, padx=(0, 10))

        # 应用按钮
        self.apply_button = ttk.Button(control_frame, text="应用", command=self._apply_manual_power, width=10)
        self.apply_button.pack(side=tk.LEFT, padx=5)

        # 模式状态标签
        self.mode_label = ttk.Label(control_frame, text="当前模式：自动", font=("Microsoft YaHei", 12, "bold"), foreground="green")
        self.mode_label.pack(side=tk.RIGHT, padx=10)

        # ===== 图表区 =====
        chart_frame = ttk.LabelFrame(self.root, text="实时曲线", padding=10)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # 创建 matplotlib 图表
        self.figure = Figure(figsize=(9, 5), dpi=100)
        self.ax = self.figure.add_subplot(111)

        # 设置中文字体
        self._setup_chinese_font()

        # 初始化曲线
        self.line_power, = self.ax.plot([], [], 'r-', linewidth=1.5, label='功率 (kW)')
        self.line_feed, = self.ax.plot([], [], 'b-', linewidth=1.5, label='给矿量 (t/h)')
        self.line_concentration, = self.ax.plot([], [], 'm-', linewidth=1.5, label='浓度 (%)')

        # 设置图表属性
        self.ax.set_xlabel('时间 (秒)', fontsize=11)
        self.ax.set_ylabel('数值', fontsize=11)
        self.ax.set_title('磨矿过程实时监控曲线', fontsize=13, fontweight='bold')
        self.ax.legend(loc='upper left', fontsize=10)
        self.ax.grid(True, alpha=0.3)

        # 创建 FigureCanvasTkAgg
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 初始化按钮状态（默认自动模式）
        self.auto_button.config(state=tk.DISABLED)
        self.power_entry.config(state=tk.DISABLED)
        self.apply_button.config(state=tk.DISABLED)

    def _set_auto_mode(self):
        """切换到自动模式"""
        self.control_mode = 'auto'
        self.sensor.set_mode('auto')
        self.auto_button.config(state=tk.DISABLED)
        self.manual_button.config(state=tk.NORMAL)
        self.power_entry.config(state=tk.DISABLED)
        self.apply_button.config(state=tk.DISABLED)
        self.mode_label.config(text="当前模式：自动", foreground="green")
        print("[主程序] 切换到自动模式")

    def _set_manual_mode(self):
        """切换到手动模式"""
        self.control_mode = 'manual'
        self.sensor.set_mode('manual')
        self.auto_button.config(state=tk.NORMAL)
        self.manual_button.config(state=tk.DISABLED)
        self.power_entry.config(state=tk.NORMAL)
        self.apply_button.config(state=tk.NORMAL)
        self.mode_label.config(text="当前模式：手动", foreground="orange")
        print("[主程序] 切换到手动模式")

    def _apply_manual_power(self):
        """应用手动输入的功率值"""
        try:
            power_value = float(self.power_entry_var.get())
            if 1000 <= power_value <= 1600:
                self.sensor.set_manual_power(power_value)
            else:
                print(f"[主程序] 功率值超出范围 (1000-1600 kW)，已自动限制")
                self.sensor.set_manual_power(power_value)
        except ValueError:
            print("[主程序] 无效的功率值，请输入数字")

    def _setup_chinese_font(self):
        """设置 matplotlib 中文字体"""
        # 尝试使用系统中文字体
        font_names = ['Microsoft YaHei', 'SimHei', 'KaiTi', 'SimSun', 'Arial Unicode MS']
        for font_name in font_names:
            try:
                fm.findfont(font_name, fallback_to_default=False)
                matplotlib.rcParams['font.sans-serif'] = [font_name]
                matplotlib.rcParams['axes.unicode_minus'] = False
                break
            except Exception:
                continue

    def _control_loop(self):
        """
        控制循环（在后台线程中运行）
        每 control_cycle 秒执行一次：采集数据 -> 决策 -> 执行
        """
        while self.running:
            try:
                # 1. 采集传感器数据
                sensor_data = self.sensor.get_all_data()

                # 2. 规则引擎决策
                control_cmd = self.rule_engine.decide(sensor_data)

                # 3. 执行控制指令
                current_feed = sensor_data['feed_rate']
                current_water = sensor_data['water_rate']
                new_feed, new_water = self.rule_engine.execute(control_cmd, current_feed, current_water)
                self.sensor.set_feed_rate(new_feed)
                self.sensor.set_water_rate(new_water)

                # 4. 更新数据（线程安全）
                with self.data_lock:
                    self.elapsed_time += self.control_cycle
                    self.time_data.append(self.elapsed_time)
                    self.power_data.append(sensor_data['power'])
                    self.feed_rate_data.append(new_feed)
                    self.concentration_data.append(sensor_data['concentration'])
                    self.water_rate_data.append(new_water)

                    # 更新当前显示值
                    self.current_power = sensor_data['power']
                    self.current_sound = sensor_data['sound']
                    self.current_concentration = sensor_data['concentration']
                    self.current_feed_rate = new_feed
                    self.current_water_rate = new_water
                    self.current_action = control_cmd['action_desc']

                    # 只保留最近 max_data_points 个数据点
                    if len(self.time_data) > self.max_data_points:
                        self.time_data = self.time_data[-self.max_data_points:]
                        self.power_data = self.power_data[-self.max_data_points:]
                        self.feed_rate_data = self.feed_rate_data[-self.max_data_points:]
                        self.concentration_data = self.concentration_data[-self.max_data_points:]
                        self.water_rate_data = self.water_rate_data[-self.max_data_points:]

                # 5. 休眠到下一个控制周期
                time.sleep(self.control_cycle)

            except Exception as e:
                print(f"[主程序] 控制循环异常: {e}")
                time.sleep(1)

    def _schedule_chart_update(self):
        """
        调度图表刷新
        使用 root.after 在主线程中定期调用更新函数，避免线程安全问题
        """
        if self.running:
            self._update_chart()
            self.root.after(self.chart_refresh_interval, self._schedule_chart_update)

    def _update_chart(self):
        """更新图表和标签显示（在主线程中调用）"""
        try:
            with self.data_lock:
                # 复制数据，避免持有锁时间过长
                time_data = list(self.time_data)
                power_data = list(self.power_data)
                feed_data = list(self.feed_rate_data)
                concentration_data = list(self.concentration_data)
                water_data = list(self.water_rate_data)
                current_power = self.current_power
                current_sound = self.current_sound
                current_concentration = self.current_concentration
                current_feed = self.current_feed_rate
                current_water = self.current_water_rate
                current_action = self.current_action
                elapsed_time = self.elapsed_time

            # 更新顶部标签
            self.power_label.config(text=f"{current_power:.2f} kW")
            self.sound_label.config(text=f"{current_sound:.2f} dB")
            self.feed_label.config(text=f"{current_feed:.2f} t/h")
            self.concentration_label.config(text=f"{current_concentration:.2f} %")
            self.water_label.config(text=f"{current_water:.2f} m³/h")
            self.action_label.config(text=current_action)
            self.time_label.config(text=f"{elapsed_time} 秒")

            # 浓度超标时标签变红
            if current_concentration > 85:
                self.concentration_label.config(foreground="red")
            else:
                self.concentration_label.config(foreground="purple")

            # 控制指令颜色
            if "浓度超标" in current_action:
                self.action_label.config(foreground="red")
            elif "减少" in current_action:
                self.action_label.config(foreground="red")
            elif "增加" in current_action:
                self.action_label.config(foreground="blue")
            else:
                self.action_label.config(foreground="green")

            # 更新图表数据
            if len(time_data) > 0:
                self.line_power.set_data(time_data, power_data)
                self.line_feed.set_data(time_data, feed_data)
                self.line_concentration.set_data(time_data, concentration_data)

                # 自动调整坐标轴范围
                self.ax.set_xlim(max(0, time_data[0]), max(time_data[-1], 10))

                # 计算 Y 轴范围（同时考虑所有数据）
                all_values = power_data + feed_data + concentration_data
                if all_values:
                    y_min = min(all_values) * 0.95
                    y_max = max(all_values) * 1.05
                    self.ax.set_ylim(y_min, y_max)

                # 重绘图表
                self.canvas.draw_idle()

        except Exception as e:
            print(f"[主程序] 图表更新异常: {e}")

    def on_closing(self):
        """窗口关闭事件处理"""
        print("[主程序] 正在关闭系统...")
        self.running = False
        # 等待控制线程结束（最多等待2秒）
        if self.control_thread.is_alive():
            self.control_thread.join(timeout=2)
        self.root.destroy()
        print("[主程序] 系统已关闭")


def main():
    """主函数"""
    print("=" * 50)
    print("磨矿专家系统 - 实时监控")
    print("=" * 50)

    # 创建主窗口
    root = tk.Tk()

    # 创建系统实例
    app = GrindingExpertSystem(root)

    # 运行主循环
    root.mainloop()


if __name__ == '__main__':
    main()
