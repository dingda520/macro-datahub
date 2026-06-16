# 参赛报告提纲

## 1. 背景理解

宏观经济指标是金融市场研究、资产配置、政策分析、风险预警和智能投研系统的重要基础数据。全球宏观数据存在来源分散、口径不一、频率不统一、单位混杂、修订频繁等问题，因此需要构建统一、可追溯、可程序化调用的数据服务。

## 2. 项目目标

本项目构建 Macro DataHub：全球宏观经济指标采集与结构化查询系统。系统能够接入官方公开数据源，对指标进行统一编码和元数据治理，并输出标准化 JSON。

## 3. 数据源

V1 已接入：

- World Bank Indicators API
- U.S. Bureau of Labor Statistics Public Data API

后续可扩展：

- IMF
- OECD
- Eurostat
- ECB
- BIS

## 4. 指标体系

V1 覆盖：

- GDP_NOMINAL
- GDP_REAL_GROWTH
- EXPORTS
- IMPORTS
- TRADE_BALANCE
- CPI_LEVEL
- CPI_YOY
- UNEMP_RATE
- NONFARM_PAYROLL

## 5. 技术架构

数据源 API → 接入层 → 标准化层 → 质量校验层 → HTTP 查询服务 → 前端展示 / JSON 输出

## 6. 标准化 JSON 输出

字段包括：

- request
- series
- indicator_code
- country_code
- frequency
- unit
- seasonal_adjustment
- calculation
- source
- last_updated
- observations
- quality_report
- error

## 7. 数据质量校验

包括：

- 观测值数量
- 缺失期数
- 重复观测值
- 异常值提醒
- 单位一致性
- 来源可追溯

## 8. 运行与演示

双击 START_HERE.bat 即可运行，无需 pip、uvicorn 或 PATH 配置。

## 9. 应用价值

系统可用于金融研究看板、AIGC/Agent 工具调用、宏观数据查询、跨国指标比较和策略研究数据底座。
