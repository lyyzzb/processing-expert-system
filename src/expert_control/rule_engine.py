# -*- coding: utf-8 -*-
"""
专家控制规则引擎
根据传感器数据和预设规则，生成控制指令
"""

import yaml
import os


class RuleEngine:
    """磨矿专家控制规则引擎"""

    def __init__(self, config_path=None):
        """
        初始化规则引擎

        Args:
            config_path: 配置文件路径，默认为项目根目录下的 config.yaml
        """
        # 设置默认配置文件路径
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(base_dir, 'config.yaml')

        # 读取配置文件
        self.config = self._load_config(config_path)

        # 从配置中提取规则参数
        rules_config = self.config['rules']
        self.power_high_threshold = rules_config['power_high_threshold']    # 功率高阈值
        self.power_low_threshold = rules_config['power_low_threshold']      # 功率低阈值
        self.feed_adjust_step = rules_config['feed_adjust_step']            # 给矿量调整步长
        self.concentration_high_threshold = rules_config['concentration_high_threshold']  # 浓度高阈值
        self.water_adjust_step = rules_config['water_adjust_step']          # 补水量调整步长
        self.concentration_feed_reduce_step = rules_config['concentration_feed_reduce_step']  # 浓度超标时减矿量

        print(f"[规则引擎] 初始化完成，功率高阈值: {self.power_high_threshold} kW，调整步长: {self.feed_adjust_step} t/h")
        print(f"[规则引擎] 浓度高阈值: {self.concentration_high_threshold} %，补水步长: {self.water_adjust_step} m³/h")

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

    def decide(self, sensor_data):
        """
        根据传感器数据进行决策，生成控制指令

        Args:
            sensor_data: 传感器数据字典，包含 power, sound, feed_rate, concentration 等

        Returns:
            dict: 控制指令字典，包含 feed_rate 和 water_rate 调整量
        """
        power = sensor_data.get('power', 0)
        concentration = sensor_data.get('concentration', 0)
        current_feed = sensor_data.get('feed_rate', 0)

        feed_rate_adjust = 0  # 给矿量调整量，0 表示保持
        water_rate_adjust = 0  # 补水量调整量，0 表示保持
        action_desc = "保持"  # 动作描述

        # 规则1：浓度过高，增加补水并减少矿量
        if concentration > self.concentration_high_threshold:
            water_rate_adjust = self.water_adjust_step
            feed_rate_adjust = -self.concentration_feed_reduce_step
            action_desc = f"浓度超标：补水+{self.water_adjust_step} m³/h，矿量-{self.concentration_feed_reduce_step} t/h"
            print(f"[规则引擎] 浓度 {concentration} % 超过阈值 {self.concentration_high_threshold} %，"
                  f"触发规则：增加补水 {self.water_adjust_step} m³/h，减少给矿量 {self.concentration_feed_reduce_step} t/h")

        # 规则2：功率过高，减少给矿量
        elif power > self.power_high_threshold:
            feed_rate_adjust = -self.feed_adjust_step
            action_desc = f"减少 {self.feed_adjust_step} t/h"
            print(f"[规则引擎] 功率 {power} kW 超过阈值 {self.power_high_threshold} kW，"
                  f"触发规则：减少给矿量 {self.feed_adjust_step} t/h")

        # 规则3：功率过低，增加给矿量（预留功能）
        elif power < self.power_low_threshold:
            feed_rate_adjust = self.feed_adjust_step
            action_desc = f"增加 {self.feed_adjust_step} t/h"
            print(f"[规则引擎] 功率 {power} kW 低于阈值 {self.power_low_threshold} kW，"
                  f"触发规则：增加给矿量 {self.feed_adjust_step} t/h")

        # 规则4：正常，保持
        else:
            print(f"[规则引擎] 功率 {power} kW，浓度 {concentration} % 均在正常范围内，"
                  f"保持当前给矿量 {current_feed} t/h")

        control_cmd = {
            'feed_rate': feed_rate_adjust,
            'water_rate': water_rate_adjust,
            'action_desc': action_desc
        }

        return control_cmd

    def execute(self, control_cmd, current_feed_rate, current_water_rate):
        """
        执行控制指令，计算新的给矿量和补水量

        Args:
            control_cmd: 控制指令字典
            current_feed_rate: 当前给矿量
            current_water_rate: 当前补水量

        Returns:
            tuple: (新的给矿量, 新的补水量)
        """
        feed_adjust = control_cmd.get('feed_rate', 0)
        water_adjust = control_cmd.get('water_rate', 0)

        new_feed_rate = current_feed_rate + feed_adjust
        new_water_rate = current_water_rate + water_adjust

        # 限制给矿量在合理范围内
        min_feed = self.config['rules']['min_feed_rate']
        max_feed = self.config['rules']['max_feed_rate']
        new_feed_rate = max(min_feed, min(max_feed, new_feed_rate))

        # 限制补水量在合理范围内
        min_water = self.config['rules']['min_water_rate']
        max_water = self.config['rules']['max_water_rate']
        new_water_rate = max(min_water, min(max_water, new_water_rate))

        print(f"[规则引擎] 执行控制：给矿量 {current_feed_rate}→{new_feed_rate} t/h，"
              f"补水量 {current_water_rate}→{new_water_rate} m³/h")

        return new_feed_rate, new_water_rate


if __name__ == '__main__':
    # 简单测试
    engine = RuleEngine()

    # 测试高浓度场景
    test_data_high_conc = {'power': 1350, 'concentration': 88, 'feed_rate': 100, 'water_rate': 50}
    cmd = engine.decide(test_data_high_conc)
    print(f"高浓度测试 - 控制指令: {cmd}")
    new_feed, new_water = engine.execute(cmd, 100, 50)
    print(f"高浓度测试 - 新给矿量: {new_feed} t/h，新补水量: {new_water} m³/h")

    # 测试高功率场景
    test_data_high = {'power': 1450, 'concentration': 80, 'feed_rate': 100, 'water_rate': 50}
    cmd = engine.decide(test_data_high)
    print(f"高功率测试 - 控制指令: {cmd}")

    # 测试正常场景
    test_data_normal = {'power': 1350, 'concentration': 80, 'feed_rate': 100, 'water_rate': 50}
    cmd = engine.decide(test_data_normal)
    print(f"正常测试 - 控制指令: {cmd}")
