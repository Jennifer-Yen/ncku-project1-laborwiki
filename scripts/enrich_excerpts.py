"""Add checked short primary-source excerpts; these are not full-document snapshots."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
path = root / 'data/sources.json'
sources = json.loads(path.read_text(encoding='utf-8'))
excerpts = {
 'LAW-38': '勞工在同一雇主或事業單位，繼續工作滿一定期間者，應依下列規定給予特別休假：一、六個月以上一年未滿者，三日。二、一年以上二年未滿者，七日。三、二年以上三年未滿者，十日。四、三年以上五年未滿者，每年十四日。五、五年以上十年未滿者，每年十五日。六、十年以上者，每一年加給一日，加至三十日為止。',
 'LAW-32-1': '雇主依第三十二條第一項及第二項規定使勞工延長工作時間，或使勞工於第三十六條所定休息日工作後，依勞工意願選擇補休並經雇主同意者，應依勞工工作之時數計算補休時數。',
 'MOL-REST': '凡適用勞動基準法之事業單位，其僱用之勞工（包括工讀生、部分時間工作者等）均受該法保障。部分工時勞工如於法定休息日出勤工作，即使當週正常工作時間未達40小時，仍應依休息日出勤工資加給標準計給工資。',
 'MOL-LEAVE': '但部分工時勞工每週工作日數與該事業單位之全時勞工相同，僅每日工作時數較短者，仍應依勞動基準法第 38 條規定給予休假日數。',
 'MOL-OT': '勞工於平日或休息日加班，雇主必須給付加班費，雙方經協商後可將加班時數換成補休，但雇主不得強迫勞工只可以補休。',
 'JUD-PROB-161': '試用期間內之解僱事由，以不能勝任工作為由解僱試用勞工時，不必要求至確不能勝任之程度，只要雇主能合理證明勞工大致不能勝任工作之程度，即可許之。',
 'JUD-PROB-195': '準此，除非雇主有權利濫用之情事，否則，法律上即應容許雇主在試用期間內有較大之彈性，以所試用之勞工不適格為由而行使其所保留之解僱權。'
}
for source in sources:
 if source['id'] in excerpts:
  source['original_excerpt'] = excerpts[source['id']]
  source['excerpt_note'] = '2026-11-20查閱原始頁面核對的短節錄，不代表已收錄全文；須並讀摘要中的案情與適用限制。'
path.write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf-8')
print('Primary excerpts:', len(excerpts))
