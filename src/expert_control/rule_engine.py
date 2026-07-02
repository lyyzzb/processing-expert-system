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

        print(f"[规则引擎] 初始化完成，功率高阈值: {self.power_high_threshold} kW，调整步长: {self.feed_adjust_step} t/h")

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
            sensor_data: 传感器数据字典，包含 power, sound, feed_rate 等

        Returns:
            dict: 控制指令字典，如 {'feed_rate': -5} 表示给矿量减少 5 t/h，
                  {'feed_rate': 0} 表示保持不变
        """
        power = sensor_data.get('power', 0)
        current_feed = sensor_data.get('feed_rate', 0)

        feed_rate_adjust = 0  # 给矿量调整量，0 表示保持
        action_desc = "保持"  # 动作描述

        # 规则1：功率过高，减少给矿量
        if power > self.power_high_threshold:
            feed_rate_adjust = -self.feed_adjust_step
            action_desc = f"减少 {self.feed_adjust_step} t/h"
            print(f"[规则引擎] 功率 {power} kW 超过阈值 {self.power_high_threshold} kW，"
                  f"触发规则：减少给矿量 {self.feed_adjust_step} t/h")

        # 规则2：功率过低，增加给矿量（预留功能）
        elif power < self.power_low_threshold:
            feed_rate_adjust = self.feed_adjust_step
            action_desc = f"增加 {self.feed_adjust_step} t/h"
            print(f"[规则引擎] 功率 {power} kW 低于阈值 {self.power_low_threshold} kW，"
                  f"触发规则：增加给矿量 {self.feed_adjust_step} t/h")

        # 规则3：功率正常，保持
        else:
            print(f"[规则引擎] 功率 {power} kW 在正常范围内，保持当前给矿量 {current_feed} t/h")

        control_cmd = {
            'feed_rate': feed_rate_adjust,
            'action_desc': action_desc
        }

        return control_cmd

    def execute(self, control_cmd, current_feed_rate):
        """
        执行控制指令，计算新的给矿量

        Args:
            control_cmd: 控制指令字典
            current_feed_rate: 当前给矿量

        Returns:
            float: 新的给矿量
        """
        feed_adjust = control_cmd.get('feed_rate', 0)
        new_feed_rate = current_feed_rate + feed_adjust

        # 限制给矿量在合理范围内
        min_feed = self.config['rules']['min_feed_rate']
        max_feed = self.config['rules']['max_feed_rate']
        new_feed_rate = max(min_feed, min(max_feed, new_feed_rate))

        print(f"[规则引擎] 执行控制：当前给矿量 {current_feed_rate} t/h，"
              f"调整量 {feed_adjust} t/h，新给矿量 {new_feed_rate} t/h")

        return new_feed_rate


if __name__ == '__main__':
    # 简单测试
    engine = RuleEngine()

    # 测试高功率场景
    test_data_high = {'power': 1450, 'feed_rate': 100}
    cmd = engine.decide(test_data_high)
    print(f"高功率测试 - 控制指令: {cmd}")

    # 测试正常功率场景
    test_data_normal = {'power': 1350, 'feed_rate': 100}
    cmd = engine.decide(test_data_normal)
    print(f"正常功率测试 - 控制指令: {cmd}")

    # 测试低功率场景
    test_data_low = {'power': 1150, 'feed_rate': 100}
    cmd = engine.decide(test_data_low)
    print(f"低功率测试 - 控制指令: {cmd}")
