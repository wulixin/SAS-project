#===============================================================================
#
#                    ETF 每周标签跟新
#
#===============================================================================
{library(dplyr)
library(flexdashboard)
library(ggrepel)
library(lubridate)
library(forcats) 
library(proto)
library(ggmap)
library(DT)
library(highcharter)
library(viridisLite)
library(treemap)
library(flexdashboard)
library(RJSONIO)
library(tvthemes)
library(dygraphs)
library(ggplot2) 
library(plotly)
library(highcharter)
library(ggvis)
library(ggmap)
#other packages
library(dplyr)
library(MAPA)
library(magick)
library(nnfor)
library(data.table)
library(quantmod)
library(PerformanceAnalytics)
library(TTR)
library(nnfor)
library(forecast)
library(xts)
library(zoo)
library(PortfolioAnalytics)
library(Quandl)
library(astsa)
library(flexdashboard)
library(dplyr)
#finance packages 
library(readr)
library(devtools)
library(foreach)
library(Tushare)
library(lubridate)
library(Quandl)
library(quantmod)
library(PerformanceAnalytics)
library(foreach)
library(xts)
library(TTR)
library(data.table)
library(dplyr)
library(Tushare)
library(tidyverse)
library(forcats)
library(MAPA)
library(magick)
library(nnfor)
library(astsa)
library(flexdashboard)
#plot packages 
library(dygraphs)
library(ggplot2)
library(plotly)
library(highcharter)
library(ggvis)
library(ggmap)
#finance packages 
library(readr)
library(devtools)
library(lubridate)
library(billboarder)
library(wordcloud2)
library(jiebaR)
library(tmcn)
library(gplots)
library(RColorBrewer)
library(heatmaply)
#library(d3heatmap)
library(quantmod)
library(shiny)
library(shinyWidgets)
library(bs4Dash)
library(plotly)
library(shiny)
#library(fontawesome)
library(DT)
library(shinydashboard)
library(leaflet)
library(dygraphs)
library(visNetwork)
library(treemap)
library(viridis)
library(RColorBrewer)
library(highcharter)
library(ggplot2)
library(echarts4r)
library(ECharts2Shiny)
library(data.table)
library(dplyr)
library(jsonlite)
library(Tushare)
library(xts)}

###日期参数设置
today<-ymd(Sys.Date())
today<-str_remove(str_remove(Sys.Date(), "-"),"-")
latest_month<-str_remove(str_remove(Sys.Date()-150, "-"),"-")
start_date<-Sys.Date()-years(1)


pro_api<-function (token) {
  http_url <- "http://api.Tushare.pro"
  return(function(api_name, ...) {
    params <- list(token = token, api_name = api_name, params = list(...))
    r <- httr::POST(http_url, body = params, encode = "json")
    res <- httr::content(r, "parsed", "application/json")
    if (is.null(res$data)) {
      return(NULL)
    }
    columns <- res$data$fields
    items <- res$data$items
    df <- as.data.frame(data.table::rbindlist(items))
    colnames(df) <- columns
    return(df)
  }) }


pro <-pro_api(token ='fe8102bf83f5f83f6608aa46fa5e985c534c227786236a1192e5fd55')

library(dplyr)
library(tidyverse)
library(tidyr)
library(readxl)
library(readr)
library(lubridate)
dataETF<-read_excel('/Users/wulixin/Downloads/基金行情-3.xlsx',sheet="基金行情")
dataETF$交易日期<-ymd(dataETF$交易日期)
dataETF$`涨跌幅（%）`<-as.numeric(dataETF$`涨跌幅（%）`)
dataETF$`成交金额(万元)`<-as.numeric(dataETF$`成交金额(万元)`)
dataETF$证券简称<-as.factor(dataETF$证券简称)
dataETF$前收<-as.numeric(dataETF$前收)
dataETF$开盘<-as.numeric(dataETF$开盘)
dataETF$最高<-as.numeric(dataETF$最高)
dataETF$最低<-as.numeric(dataETF$最低)
dataETF$今收<-as.numeric(dataETF$今收)
dataETF$高开<-ifelse((dataETF$开盘-dataETF$前收)>0,'高开','低开')
dataETF$pct_ch<-dataETF$`涨跌幅（%）`/100
dataETF$type<-ifelse(dataETF$pct_ch>0.04 ,"本周有大资金介入",
                     ifelse(dataETF$pct_ch>0.02 ,"近期看涨",
                            ifelse(dataETF$pct_ch>-0.01 ,"近期不看跌",
                                   ifelse(dataETF$pct_ch>-0.03 ,"温和看跌","本周有大资金流出"))))
dataETF$周<-week(dataETF$交易日期)
dataETF$星期几<-wday(dataETF$交易日期)
dataETF$星期<-case_when(dataETF$星期几== 1 ~ '星期一',
                      dataETF$星期几== 2 ~ '星期二',
                      dataETF$星期几== 3 ~ '星期三',
                      dataETF$星期几== 4 ~ '星期四',
                      dataETF$星期几== 5 ~ '星期五',
                      dataETF$星期几== 6 ~ '星期六',
                      dataETF$星期几== 7 ~ '星期日')
ETF_Stra<-read_excel('//Users//wulixin//Desktop//ETF未来产业标签.xlsx',sheet="ETF策略")


### ETF 低估价值挖掘标签
ETF_ALL<-dataETF%>%left_join(ETF_Stra)

ETF_ALL$低位低估<-ifelse(ETF_ALL$今收>1.2,'高价ETF',
                     ifelse(ETF_ALL$今收>0.8,'潜在黑马',
                            ifelse(ETF_ALL$今收>0.6,'估值合理','严重低估')))


### ETF 量化识别

ETF_ALL<-ETF_ALL%>%
  filter(! Type == 'NA')%>%
  mutate(bdx=最高-最低)

ETF_ALL$量化参与度<-ifelse(ETF_ALL$bdx>0.05,'量化深度参与',' ')

### 近期表现标签

ETF_ALL$近期有表现<-ifelse(ETF_ALL$pct_ch>0.05,'连续爆发',
                      ifelse(ETF_ALL$pct_ch>0.03,'近期资金介入', 
                             ifelse(ETF_ALL$pct_ch>0.001,'有上涨可能','调整中')))

write.csv(ETF_ALL,"/Users/wulixin/Downloads/2027年ETF标签画像.csv")



## 微信公众号知识库
# 写入 TXT，制表符分隔
write.table(ETF_ALL, "/Users/wulixin/Desktop/2027年ETF标签画像.txt", 
            sep = "\t", 
            row.names = FALSE, 
            quote = FALSE, 
            fileEncoding = "UTF-8")






