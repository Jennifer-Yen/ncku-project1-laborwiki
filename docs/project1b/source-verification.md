# 參考標準與文獻查閱紀錄

查閱日期：2026-11-23。下列查閱用於核對題目的參考標準，不更新受測系統的2026-11-20資料快照；三版本無一取得額外即時網頁資料。

|來源|核對內容|界線|
|---|---|---|
|[全國法規資料庫：勞動基準法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=N0030001)|第1條最低標準、第24條加班、第30條一般正常工時、第32條之1補休、第38條年資與特休。|測試均限定適用條件；沒有將一般工時推成所有特殊制度的通則。|
|[勞動部：部分工時特休](https://www.mol.gov.tw/1607/28690/2282/2284/2292/81202/)|年度正常工時比例與相同週工作日數的例外。|現行頁另標更新日2025-09-01；快照所記2025-07-07為發布日期。|
|[勞動部：部分工時休息日](https://www.mol.gov.tw/1607/28690/2282/2284/2292/7246/)|適用勞基法之部分工時與法定休息日出勤加給。|不把所有未排班日都當法定休息日。|
|[勞動部：加班費計算](https://www.mol.gov.tw/1607/28162/28166/28180/81521/81707/)|平日加給、補休合意、屆期或契約終止未補休處理。|日期、工資和時數未知時不給精確個人金額。|
|[勞動部：試用期間](https://www.mol.gov.tw/1607/28690/2282/2326/2288/7100/)|行政問答要求合理誠信約定及終止時的相關法規。|行政說明不等於對特定案件的司法裁判。|
|[臺北地院114年度勞簡字161號](https://judgment.judicial.gov.tw/FJUD/printData.aspx?id=TPDV%2C114%2C%E5%8B%9E%E7%B0%A1%2C161%2C20260508%2C1)|法院理由三㈠對試用合意、職務適格與合理證明的討論。|只描述該裁判見解；不確認後續審級與確定情形。|
|[臺北地院114年度勞訴字195號](https://judgment.judicial.gov.tw/FJUD/printData.aspx?id=TPDV%2C114%2C%E5%8B%9E%E8%A8%B4%2C195%2C20250829%2C1)|法院理由三㈠對合理試用、終止權保留與權利濫用限制的討論。|不把該案的終止彈性推廣為雇主一律可任意解僱。|

每題的來源ID與簡短參考理由都已在 `cases.json` 與原始 `data/project1b_test.json` 中保存。標註由AI助手協助、沒有獨立雙人或法律專家標註，不能計算或宣稱標註者一致性。

方法文獻查閱：

- [Vu et al. (2024), FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)：[論文PDF](https://aclanthology.org/2024.findings-acl.813.pdf)，檢視正確性評估與錯誤前提分析。借用其評估思路，沒有將本專案稱為FreshQA重現。
- [Saeidi et al. (2018), Interpretation of Natural Language Rules in Conversational Machine Reading](https://aclanthology.org/D18-1233/)：[論文PDF](https://aclanthology.org/D18-1233.pdf)，檢視第5節Metrics、表2／4／5的分類accuracy與需要補問的任務設定。原文是micro／macro accuracy，不誤寫成macro-F1。

文獻能支持「有人用分類正確率評估規則理解、用對照評估檢索增強」的測量先例，不能替本次系統直接背書。
