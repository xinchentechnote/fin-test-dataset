# 更新日志

本文件记录标准测试数据集的全部变更。**所有数据与文档变更必须在此登记。**

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号采用语义化版本（数据集整体作为一个版本单元）。

## [Unreleased]

（无）

## [0.1.0] - 2026-12-03

### 新增（Phase 1：项目结构与规范设计）

- 初始化项目结构与 README、CHANGELOG、CONTRIBUTING。
- 新增 docs/data-model.md：定义 Instrument / Account / Product / Portfolio / 关系 / 初始状态六类对象及关系模型。
- 新增 docs/data-dictionary.md：定义 stock 目录 8 个 CSV 的字段，以及债券、基金、期货、期权的规划字段。
- 新增 docs/data-conventions.md：CSV 编码格式、ID、日期、金额、枚举注册表、空值与数据演进规范。
- 新增 docs/usage-guide.md 与 docs/examples.md：三方使用指引与示例。
- 明确关键约定：CSV（UTF-8 带 BOM）为唯一正式数据格式；ID 全仓库唯一、永不复用；数据下线改 status 不物理删除。

### 说明

- 本阶段不包含业务 CSV 数据（Phase 2 提供股票样本）与校验脚本（Phase 4 提供）。
- 债券、基金、期货、期权目录为 Phase 3 按需创建，不提前建空目录。
