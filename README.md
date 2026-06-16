# Macro DataHub OneClick

这是一次性重写的 Windows 友好版本，重点解决：

- 不依赖 `py`
- 不依赖 PATH 里的 `python`
- 不依赖 `pip install`
- 不依赖 `uvicorn`
- 不依赖 FastAPI
- 可以直接使用你电脑上的 Anaconda Python：`C:\Users\JackpoT\anaconda3\python.exe`

## 1. 最推荐运行方式

解压后，双击：

```text
START_HERE.bat
```

它会自动寻找：

```text
%USERPROFILE%\anaconda3\python.exe
%USERPROFILE%\miniconda3\python.exe
其他 PATH 中的 python.exe
```

启动成功后会自动打开浏览器。

首页：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## 2. 如果你想强制使用 Anaconda

双击：

```text
START_ANACONDA.bat
```

这个脚本固定使用：

```text
C:\Users\JackpoT\anaconda3\python.exe
```

实际脚本里使用的是 `%USERPROFILE%\anaconda3\python.exe`，所以换电脑用户名也能用。

## 3. 本版本已实现内容

### 数据源

- World Bank Indicators API
- U.S. Bureau of Labor Statistics Public Data API

### 指标

World Bank 年度指标：

- GDP_NOMINAL
- GDP_REAL_GROWTH
- EXPORTS
- IMPORTS
- TRADE_BALANCE

BLS 美国月度指标：

- CPI_LEVEL
- CPI_YOY
- UNEMP_RATE
- NONFARM_PAYROLL

### 接口

```text
GET /health
GET /countries
GET /indicators
GET /series
POST /batch-query
GET /sample-queries
GET /docs
```

示例：

```text
http://127.0.0.1:8000/series?country=US&indicator_code=CPI_YOY&start_date=2020-01&end_date=2025-12&frequency=M
```

中国名义 GDP：

```text
http://127.0.0.1:8000/series?country=CN&indicator_code=GDP_NOMINAL&start_date=2018&end_date=2024&frequency=A
```

## 4. 生成的参赛材料

启动时会自动生成：

```text
data/indicator_dictionary.csv
data/source_mapping.csv
data/country_dictionary.csv
examples/sample_queries.json
```

这些可以直接作为参赛材料的一部分。

## 5. 注意

本项目默认访问官方公开 API，因此首次查询需要联网。查询结果会缓存到：

```text
cache/
```

重复查询会优先读取缓存，速度更快。
