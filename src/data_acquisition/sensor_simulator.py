# -*- coding: utf-8 -*-
"""
传感器数据模拟器
模拟磨矿过程中的功率、磨音、给矿量等传感器数据
"""

import numpy as np
import yaml
import os


class SensorSimulator:
    """传感器模拟器类，生成模拟的磨矿过程数据"""

    def __init__(self, config_path=None):
        """
        初始化传感器模拟器

        Args:
            config_path: 配置文件路径，默认为项目根目录下的 config.yaml
        """
        # 设置默认配置文件路径
        if config_path is None:
            # 当前文件在 src/data_acquisition/ 下，向上两级到项目根目录
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(base_dir, 'config.yaml')

        # 读取配置文件
        self.config = self._load_config(config_path)

        # 从配置中提取仿真参数
        sim_config = self.config['simulation']
        self.power_mean = sim_config['power_mean']        # 功率均值
        self.power_std = sim_config['power_std']          # 功率标准差
        self.sound_mean = sim_config['sound_mean']        # 磨音均值
        self.sound_std = sim_config['sound_std']          # 磨音标准差
        self.feed_rate = sim_config['initial_feed_rate']  # 当前给矿量
        self.concentration_mean = sim_config['concentration_mean']  # 浓度均值
        self.concentration_std = sim_config['concentration_std']    # 浓度标准差
        self.water_rate = sim_config['initial_water_rate']          # 当前补水量

        # 初始化数据计数
        self.sample_count = 0

        # 模式控制：'auto' 自动仿真，'manual' 手动输入
        self.mode = 'auto'
        self.manual_power = self.power_mean  # 手动模式下的功率值
        self.manual_concentration = self.concentration_mean  # 手动模式下的浓度值

        print(f"[传感器模拟器] 初始化完成，功率均值: {self.power_mean} kW，标准差: {self.power_std} kW")
        print(f"[传感器模拟器] 初始给矿量: {self.feed_rate} t/h，初始补水量: {self.water_rate} m³/h")
        print(f"[传感器模拟器] 当前模式: {self.mode}")

    def _load_config(self, config_path):
        """
        加载 YAML 配置文件

        Args:
            config_path: 配置文件路径

        Returns:
            dict: 配置字典
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config

    def read_power(self):
        """
        读取磨机功率
        自动模式：正态分布模拟值，受给矿量影响
        手动模式：返回手动设置的功率值

        Returns:
            float: 磨机功率（kW）
        """
        if self.mode == 'manual':
            return round(self.manual_power, 2)

        # 基础功率：正态分布
        base_power = np.random.normal(self.power_mean, self.power_std)

        # 给矿量对功率的影响：给矿量每偏离初始值 10 t/h，功率变化约 20 kW
        feed_effect = (self.feed_rate - self.config['simulation']['initial_feed_rate']) * 2.0

        power = base_power + feed_effect

        # 限制功率在合理范围内
        power = max(1000, min(1600, power))

        return round(power, 2)

    def read_sound(self):
        """
        读取磨音（模拟值）

        Returns:
            float: 磨音（dB）
        """
        sound = np.random.normal(self.sound_mean, self.sound_std)
        sound = max(70, min(100, sound))  # 限制在合理范围
        return round(sound, 2)

    def read_concentration(self):
        """
        读取球磨机浓度
        自动模式：正态分布模拟值，受给矿量和补水量影响
        手动模式：返回手动设置的浓度值

        Returns:
            float: 球磨机浓度（%）
        """
        if self.mode == 'manual':
            return round(self.manual_concentration, 2)

        # 基础浓度：正态分布
        base_concentration = np.random.normal(self.concentration_mean, self.concentration_std)

        # 给矿量增加则浓度升高，补水量增加则浓度降低
        feed_effect = (self.feed_rate - self.config['simulation']['initial_feed_rate']) * 0.1
        water_effect = (self.water_rate - self.config['simulation']['initial_water_rate']) * (-0.1)

        concentration = base_concentration + feed_effect + water_effect

        # 限制浓度在合理范围内
        concentration = max(60, min(95, concentration))

        return round(concentration, 2)

    def read_feed_rate(self):
        """
        读取当前给矿量

        Returns:
            float: 给矿量（t/h）
        """
        return round(self.feed_rate, 2)

    def set_feed_rate(self, feed_rate):
        """
        设置给矿量（由控制指令调用）

        Args:
            feed_rate: 新的给矿量（t/h）
        """
        # 限制给矿量在合理范围内
        min_feed = self.config['rules']['min_feed_rate']
        max_feed = self.config['rules']['max_feed_rate']
        self.feed_rate = max(min_feed, min(max_feed, feed_rate))
        print(f"[传感器模拟器] 给矿量已更新为: {self.feed_rate:.2f} t/h")

    def set_water_rate(self, water_rate):
        """
        设置补水量（由控制指令调用）

        Args:
            water_rate: 新的补水量（m³/h）
        """
        # 限制补水量在合理范围内
        min_water = self.config['rules']['min_water_rate']
        max_water = self.config['rules']['max_water_rate']
        self.water_rate = max(min_water, min(max_water, water_rate))
        print(f"[传感器模拟器] 补水量已更新为: {self.water_rate:.2f} m³/h")

    def set_mode(self, mode):
        """
        设置工作模式

        Args:
            mode: 'auto' 自动仿真模式，'manual' 手动输入模式
        """
        if mode in ('auto', 'manual'):
            self.mode = mode
            print(f"[传感器模拟器] 切换到 {mode} 模式")
        else:
            print(f"[传感器模拟器] 无效的模式: {mode}")

    def set_manual_power(self, power):
        """
        设置手动模式下的功率值

        Args:
            power: 功率值（kW）
        """
        # 限制功率在合理范围内
        power = max(1000, min(1600, float(power)))
        self.manual_power = power
        print(f"[传感器模拟器] 手动功率已设置为: {self.manual_power:.2f} kW")

    def set_manual_concentration(self, concentration):
        """
        设置手动模式下的浓度值

        Args:
            concentration: 浓度值（%）
        """
        # 限制浓度在合理范围内
        concentration = max(60, min(95, float(concentration)))
        self.manual_concentration = concentration
        print(f"[传感器模拟器] 手动浓度已设置为: {self.manual_concentration:.2f} %")

    def get_all_data(self):
        """
        获取所有传感器数据

        Returns:
            dict: 包含 power, sound, feed_rate 的字典
        """
        self.sample_count += 1
        data = {
            'power': self.read_power(),
            'sound': self.read_sound(),
            'concentration': self.read_concentration(),
            'feed_rate': self.read_feed_rate(),
            'water_rate': round(self.water_rate, 2),
            'timestamp': self.sample_count * self.config['simulation']['sample_interval']
        }
        print(f"[传感器模拟器] 第 {self.sample_count} 次采样 - 功率: {data['power']} kW, "
              f"磨音: {data['sound']} dB, 浓度: {data['concentration']} %, "
              f"给矿量: {data['feed_rate']} t/h, 补水量: {data['water_rate']} m³/h")
        return data


if __name__ == '__main__':
    # 简单测试
    sim = SensorSimulator()
    for i in range(5):
        data = sim.get_all_data()
        print(f"测试数据 {i+1}: {data}")
