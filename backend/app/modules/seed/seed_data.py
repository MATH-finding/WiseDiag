"""
Comprehensive seed data for demo / development.

Seeds:
- 12 patients covering all risk levels, special populations, and demographics
- 13 consultations with varied review statuses and timelines
- 2 doctor users for review workflow demonstration
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.patients.models import PatientModel
from app.modules.patients.repository import PatientRepository
from app.modules.consultations.models import ConsultationModel


def _seed_date(days_ago: int) -> str:
    return (datetime.now().date() - timedelta(days=days_ago)).isoformat()


# ---------------------------------------------------------------------------
# Patient seed data
# ---------------------------------------------------------------------------
_SEED_PATIENTS = [
    PatientModel(
        id="P-001",
        patient_name="张秀兰",
        age="67",
        gender="女",
        special_population="老人",
        chief_complaint="胸痛 2 小时，伴出汗",
        present_illness="今晨活动后出现持续胸痛，向左肩放射，伴胸闷、大汗，无明显缓解。",
        past_history="高血压 10 年，2 型糖尿病 6 年，既往有冠心病病史。",
        allergy_history="无明确药物过敏史。",
        medication_history="长期服用缬沙坦、二甲双胍、阿司匹林。",
        vital_signs="BP 158/92 mmHg，P 108 次/分，SpO2 94%",
        chronic_tags=["高血压", "糖尿病", "冠心病"],
        last_visit=_seed_date(4),
        last_doctor_note="建议尽快完善心电图与肌钙蛋白检查。",
    ),
    PatientModel(
        id="P-002",
        patient_name="李明浩",
        age="8",
        gender="男",
        special_population="儿童",
        chief_complaint="持续高热 1 天",
        present_illness="昨晚起发热至 39.4℃，伴咽痛、乏力，退热后仍反复升高。",
        past_history="既往体健，有高热惊厥史。",
        allergy_history="阿奇霉素皮疹史。",
        medication_history="家属已自行口服退热药。",
        vital_signs="T 39.4℃，P 122 次/分，RR 26 次/分",
        chronic_tags=["高热观察", "惊厥史"],
        last_visit=_seed_date(7),
        last_doctor_note="建议密切观察精神状态与补液情况。",
    ),
    PatientModel(
        id="P-003",
        patient_name="王静",
        age="31",
        gender="女",
        special_population="孕妇",
        chief_complaint="咳嗽伴呼吸困难 6 小时",
        present_illness="今晨开始咳嗽加重，午后出现气促，活动后明显，夜间平卧不适。",
        past_history="孕 24 周，既往无哮喘病史。",
        allergy_history="无明确过敏史。",
        medication_history="近期仅补充叶酸与复合维生素。",
        vital_signs="P 110 次/分，RR 24 次/分，SpO2 93%",
        chronic_tags=["孕期", "呼吸道症状"],
        last_visit=_seed_date(6),
        last_doctor_note="建议优先评估呼吸状态与产科风险。",
    ),
    PatientModel(
        id="P-004",
        patient_name="陈建国",
        age="72",
        gender="男",
        special_population="老人",
        chief_complaint="呕血伴便血 1 天",
        present_illness="昨日晚间开始呕出暗红色血液，随后排黑色柏油样便 2 次，伴头晕乏力、心慌。",
        past_history="有胃溃疡病史 5 年，服用 NSAIDs 止痛，未规律复查。",
        allergy_history="否认药物过敏史。",
        medication_history="长期服用布洛芬缓释胶囊，因骨关节炎疼痛。",
        vital_signs="BP 92/58 mmHg，P 118 次/分，SpO2 96%（未吸氧）",
        chronic_tags=["消化道出血风险", "胃溃疡", "骨关节炎"],
        last_visit=_seed_date(5),
        last_doctor_note="需紧急评估循环状态，建议转诊上级医院。",
    ),
    PatientModel(
        id="P-005",
        patient_name="赵小梅",
        age="27",
        gender="女",
        special_population="孕妇",
        chief_complaint="孕 20 周产检，血压偏高",
        present_illness="产检发现血压 142/90 mmHg，轻度头痛，余无明显不适。无眼花、恶心呕吐。",
        past_history="孕 1 产 0，首胎。既往无高血压病史。",
        allergy_history="青霉素皮试阳性。",
        medication_history="孕早期开始服用复合维生素。",
        vital_signs="BP 142/90 mmHg，P 82 次/分，SpO2 98%",
        chronic_tags=["妊娠期高血压监测", "孕 20 周"],
        last_visit=_seed_date(9),
        last_doctor_note="建议加强血压监测，必要时转诊产科进一步评估。",
    ),
    PatientModel(
        id="P-006",
        patient_name="刘浩然",
        age="45",
        gender="男",
        special_population="",
        chief_complaint="高血压慢病复诊",
        present_illness="规律服药后复诊，近两周偶有头昏沉感，无视物模糊，无鼻出血。",
        past_history="高血压病史 3 年，服药规律。无糖尿病、冠心病史。",
        allergy_history="无明确过敏史。",
        medication_history="苯磺酸氨氯地平 5 mg，每日一次。",
        vital_signs="BP 136/86 mmHg，P 76 次/分，SpO2 97%",
        chronic_tags=["高血压", "慢病管理"],
        last_visit=_seed_date(25),
        last_doctor_note="血压控制尚可，建议继续当前方案，3 个月后复查。",
    ),
    PatientModel(
        id="P-007",
        patient_name="王思琪",
        age="5",
        gender="女",
        special_population="儿童",
        chief_complaint="持续高热 2 天，伴咽痛",
        present_illness="2 天前开始发热，最高 40.1℃，口服美林后体温可退，数小时后再次升高，伴咽痛、拒食。",
        past_history="既往体健，否认惊厥史。",
        allergy_history="头孢克肟皮疹史。",
        medication_history="美林退热药（家属自行使用）。",
        vital_signs="T 39.8℃，P 128 次/分，RR 28 次/分，SpO2 97%",
        chronic_tags=["急性上呼吸道感染", "高热观察"],
        last_visit=_seed_date(4),
        last_doctor_note="建议完善血常规及 CRP，排除细菌感染，关注精神状态。",
    ),
    PatientModel(
        id="P-008",
        patient_name="张伟",
        age="58",
        gender="男",
        special_population="",
        chief_complaint="糖尿病慢病复诊，查血糖",
        present_illness="规律服用二甲双胍，近三月空腹血糖控制在 7.2～8.5 mmol/L，餐后偶有 12 mmol/L。",
        past_history="2 型糖尿病 8 年，高脂血症 3 年。",
        allergy_history="磺胺类药物过敏史。",
        medication_history="二甲双胍 0.5 g 每日两次，阿托伐他汀 20 mg 每晚一次。",
        vital_signs="BP 130/82 mmHg，P 74 次/分，SpO2 97%，空腹血糖 7.8 mmol/L",
        chronic_tags=["2 型糖尿病", "高脂血症", "慢病管理"],
        last_visit=_seed_date(30),
        last_doctor_note="血糖控制基本达标，建议维持当前方案，6 个月复查糖化血红蛋白。",
    ),
    PatientModel(
        id="P-009",
        patient_name="李秀英",
        age="78",
        gender="女",
        special_population="老人",
        chief_complaint="头晕、乏力 1 周",
        present_illness="近 1 周无明显诱因出现头晕，行走不稳，乏力明显，偶有眼前发黑。无肢体麻木及抽搐。",
        past_history="有腔隙性脑梗死病史 2 年（未遗留明显后遗症），否认高血压、糖尿病病史。",
        allergy_history="否认药物过敏史。",
        medication_history="阿司匹林 100 mg 每日一次。",
        vital_signs="BP 118/72 mmHg，P 68 次/分，SpO2 96%，随机血糖 5.6 mmol/L",
        chronic_tags=["脑梗死后遗症", "头晕待查"],
        last_visit=_seed_date(5),
        last_doctor_note="建议完善颈动脉超声及头部 CT，排除新发脑血管事件。",
    ),
    PatientModel(
        id="P-010",
        patient_name="孙浩宇",
        age="52",
        gender="男",
        special_population="",
        chief_complaint="呼吸困难伴胸闷 5 天",
        present_illness="5 天前受凉后出现咳嗽、咳白色粘痰，渐出现活动后呼吸困难，夜间尚能平卧，伴轻度胸闷。",
        past_history="高血压 5 年，吸烟 30 年（每日约 20 支），否认哮喘病史。",
        allergy_history="否认药物过敏史。",
        medication_history="硝苯地平控释片 30 mg 每日一次。",
        vital_signs="BP 142/88 mmHg，P 98 次/分，RR 22 次/分，SpO2 92%（未吸氧）",
        chronic_tags=["呼吸困难", "高血压", "吸烟史"],
        last_visit=_seed_date(4),
        last_doctor_note="建议完善胸片及心电图，排除肺部感染及心脏问题。",
    ),
    PatientModel(
        id="P-011",
        patient_name="周莉",
        age="30",
        gender="女",
        special_population="孕妇",
        chief_complaint="孕 28 周常规产检",
        present_illness="孕 28 周常规产检，无头晕头痛，无腹痛阴道出血，胎动正常。",
        past_history="孕 2 产 1，首胎顺产。孕早期无特殊异常。",
        allergy_history="无明确过敏史。",
        medication_history="孕 12 周起补充铁剂及复合维生素。",
        vital_signs="BP 118/76 mmHg，P 78 次/分，SpO2 98%",
        chronic_tags=["宫内孕 28 周", "常规产检"],
        last_visit=_seed_date(6),
        last_doctor_note="产检未见明显异常，继续当前孕期管理。",
    ),
    PatientModel(
        id="P-012",
        patient_name="吴德福",
        age="82",
        gender="男",
        special_population="老人",
        chief_complaint="发热、咳嗽咳痰 3 天",
        present_illness="3 天前受凉后出现发热（最高 38.6℃），咳嗽、咳黄色粘痰，伴乏力和食欲下降。",
        past_history="慢性阻塞性肺疾病（COPD）10 年，长期使用吸入制剂。有冠心病史。",
        allergy_history="青霉素皮试阳性。",
        medication_history="沙美特罗氟替卡松吸入剂每日两次，硝酸异山梨酯片 10 mg 每日三次。",
        vital_signs="T 38.2℃，P 96 次/分，RR 24 次/分，SpO2 91%（未吸氧）",
        chronic_tags=["COPD", "冠心病", "发热待查"],
        last_visit=_seed_date(4),
        last_doctor_note="考虑 COPD 急性加重可能性大，建议完善血常规及胸片，必要时升级抗生素。",
    ),
]


# ---------------------------------------------------------------------------
# Consultation seed data
# ---------------------------------------------------------------------------

def _utc_dt(days_ago: int, hour: int = 10, minute: int = 0) -> datetime:
    """Return a UTC datetime N days ago at the given hour/minute."""
    return datetime.now(timezone.utc).replace(
        hour=hour, minute=minute, second=0, microsecond=0
    ) - timedelta(days=days_ago)


def _doctor_dt(days_ago: int, hour: int = 10, minute: int = 30) -> datetime | None:
    return datetime.now(timezone.utc).replace(
        hour=hour, minute=minute, second=0, microsecond=0
    ) - timedelta(days=days_ago)


_SEED_CONSULTATIONS: list[ConsultationModel] = [
    # ------------------------------------------------------------------
    # P-001 张秀兰 — 67岁女性，高风险胸痛
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-001",
        age_snapshot="67",
        gender_snapshot="女",
        special_population="老人",
        chief_complaint="胸痛 2 小时，伴出汗",
        present_illness="今晨活动后出现持续胸痛，向左肩放射，伴胸闷、大汗，无明显缓解。",
        past_history="高血压 10 年，2 型糖尿病 6 年，既往有冠心病病史。",
        allergy_history="无明确药物过敏史。",
        medication_history="长期服用缬沙坦、二甲双胍、阿司匹林。",
        vital_signs="BP 158/92 mmHg，P 108 次/分，SpO2 94%",
        chronic_tags=["高血压", "糖尿病", "冠心病"],
        doctor_note="建议尽快完善心电图与肌钙蛋白检查。",
        visit_date=_seed_date(8),
        risk_level="高风险优先评估",
        detected_flags=["胸痛", "出汗", "呼吸困难"],
        referral_suggestion="建议立即转诊上级医院，行急诊冠脉评估。",
        safety_note="高危症状：胸痛伴出汗，需排除急性冠脉综合征。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept",
        review_note="评估建议合理，已告知患者家属尽快转诊。",
        reviewed_by_doctor_id="DR-001",
        reviewed_by_doctor_name="张明华",
        reviewed_at=_doctor_dt(3),
        created_at=_utc_dt(3),
    ),
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-001",
        age_snapshot="67",
        gender_snapshot="女",
        special_population="老人",
        chief_complaint="冠心病随访复查",
        present_illness="上次胸痛就诊后，于上级医院行冠脉 CTA 检查，提示前降支轻度狭窄，目前规律服药中，无胸闷胸痛发作。",
        past_history="高血压 10 年，2 型糖尿病 6 年，冠心病（前降支轻度狭窄）。",
        allergy_history="无明确药物过敏史。",
        medication_history="阿司匹林、氯吡格雷、瑞舒伐他汀、缬沙坦、二甲双胍。",
        vital_signs="BP 134/80 mmHg，P 72 次/分，SpO2 97%",
        chronic_tags=["高血压", "糖尿病", "冠心病"],
        doctor_note="病情稳定，继续当前方案，3 个月后复查。",
        visit_date=_seed_date(11),
        risk_level="中风险建议医生复核",
        detected_flags=["胸闷"],
        referral_suggestion="目前病情稳定，可继续基层随访管理。",
        safety_note="特殊人群（老年人），合并冠心病史，需持续关注胸痛症状变化。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept",
        review_note="随访情况良好，维持现有方案。",
        reviewed_by_doctor_id="DR-001",
        reviewed_by_doctor_name="张明华",
        reviewed_at=_doctor_dt(1),
        created_at=_utc_dt(1),
    ),

    # ------------------------------------------------------------------
    # P-002 李明浩 — 8岁男童，高风险高热
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-002",
        age_snapshot="8",
        gender_snapshot="男",
        special_population="儿童",
        chief_complaint="持续高热 1 天",
        present_illness="昨晚起发热至 39.4℃，伴咽痛、乏力，退热后仍反复升高。",
        past_history="既往体健，有高热惊厥史。",
        allergy_history="阿奇霉素皮疹史。",
        medication_history="家属已自行口服退热药。",
        vital_signs="T 39.4℃，P 122 次/分，RR 26 次/分",
        chronic_tags=["高热观察", "惊厥史"],
        doctor_note="建议密切观察精神状态与补液情况，完善血常规。",
        visit_date=_seed_date(7),
        risk_level="高风险优先评估",
        detected_flags=["持续高热", "发热"],
        referral_suggestion="建议转诊上级医院进行进一步评估。",
        safety_note="高热伴惊厥史儿童，需警惕热性惊厥再发及中枢感染。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="pending",
        review_disposition="",
        review_note="",
        reviewed_by_doctor_id="",
        reviewed_by_doctor_name="",
        reviewed_at=None,
        created_at=_utc_dt(4, hour=14, minute=30),
    ),

    # ------------------------------------------------------------------
    # P-003 王静 — 31岁孕妇，中风险呼吸
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-003",
        age_snapshot="31",
        gender_snapshot="女",
        special_population="孕妇",
        chief_complaint="咳嗽伴呼吸困难 6 小时",
        present_illness="今晨开始咳嗽加重，午后出现气促，活动后明显，夜间平卧不适。",
        past_history="孕 24 周，既往无哮喘病史。",
        allergy_history="无明确过敏史。",
        medication_history="近期仅补充叶酸与复合维生素。",
        vital_signs="P 110 次/分，RR 24 次/分，SpO2 93%",
        chronic_tags=["孕期", "呼吸道症状"],
        doctor_note="建议优先评估呼吸状态与产科风险。",
        visit_date=_seed_date(6),
        risk_level="中高风险保守评估",
        detected_flags=["咳嗽", "呼吸困难", "气促"],
        referral_suggestion="建议产科会诊评估母胎情况，必要时转诊呼吸科。",
        safety_note="孕产妇呼吸系统症状需优先排查，SpO2 偏低（93%），建议密切监测。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="pending",
        review_disposition="",
        review_note="",
        reviewed_by_doctor_id="",
        reviewed_by_doctor_name="",
        reviewed_at=None,
        created_at=_utc_dt(3, hour=16, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-004 陈建国 — 72岁男性，高风险消化道出血
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-004",
        age_snapshot="72",
        gender_snapshot="男",
        special_population="老人",
        chief_complaint="呕血伴便血 1 天",
        present_illness="昨日晚间开始呕出暗红色血液，随后排黑色柏油样便 2 次，伴头晕乏力、心慌。",
        past_history="有胃溃疡病史 5 年，服用 NSAIDs 止痛，未规律复查。",
        allergy_history="否认药物过敏史。",
        medication_history="长期服用布洛芬缓释胶囊，因骨关节炎疼痛。",
        vital_signs="BP 92/58 mmHg，P 118 次/分，SpO2 96%（未吸氧）",
        chronic_tags=["消化道出血风险", "胃溃疡", "骨关节炎"],
        doctor_note="需紧急评估循环状态，建议转诊上级医院。",
        visit_date=_seed_date(5),
        risk_level="高风险优先评估",
        detected_flags=["呕血", "便血", "黑便"],
        referral_suggestion="立即转诊上级医院急诊，行胃镜检查及循环复苏。",
        safety_note="消化道大出血高危老人，生命体征不稳定，需紧急处理与转诊。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="needs_followup",
        review_disposition="needs_followup",
        review_note="已告知患者家属病情危重，建议立即拨打 120 转诊。上级医院反馈患者已收治入院。",
        reviewed_by_doctor_id="DR-002",
        reviewed_by_doctor_name="李敏华",
        reviewed_at=_doctor_dt(2),
        created_at=_utc_dt(2, hour=9, minute=30),
    ),

    # ------------------------------------------------------------------
    # P-005 赵小梅 — 27岁孕妇，中风险妊娠高血压
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-005",
        age_snapshot="27",
        gender_snapshot="女",
        special_population="孕妇",
        chief_complaint="孕 20 周产检，血压偏高",
        present_illness="产检发现血压 142/90 mmHg，轻度头痛，余无明显不适。无眼花、恶心呕吐。",
        past_history="孕 1 产 0，首胎。既往无高血压病史。",
        allergy_history="青霉素皮试阳性。",
        medication_history="孕早期开始服用复合维生素。",
        vital_signs="BP 142/90 mmHg，P 82 次/分，SpO2 98%",
        chronic_tags=["妊娠期高血压监测", "孕 20 周"],
        doctor_note="建议加强血压监测，必要时转诊产科进一步评估。",
        visit_date=_seed_date(9),
        risk_level="特殊人群保守评估",
        detected_flags=["头痛"],
        referral_suggestion="建议产科会诊，动态监测血压，警惕子痫前期。",
        safety_note="孕 20 周血压升高，需警惕妊娠期高血压疾病进展。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept_with_edits",
        review_note="建议增加家庭自测血压频次（每日早晚各一次），2 周后复诊时带记录就诊。",
        reviewed_by_doctor_id="DR-001",
        reviewed_by_doctor_name="张明华",
        reviewed_at=_doctor_dt(4),
        created_at=_utc_dt(4, hour=11, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-006 刘浩然 — 45岁男性，常规低风险
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-006",
        age_snapshot="45",
        gender_snapshot="男",
        special_population="",
        chief_complaint="高血压慢病复诊",
        present_illness="规律服药后复诊，近两周偶有头昏沉感，无视物模糊，无鼻出血。",
        past_history="高血压病史 3 年，服药规律。无糖尿病、冠心病史。",
        allergy_history="无明确过敏史。",
        medication_history="苯磺酸氨氯地平 5 mg，每日一次。",
        vital_signs="BP 136/86 mmHg，P 76 次/分，SpO2 97%",
        chronic_tags=["高血压", "慢病管理"],
        doctor_note="血压控制尚可，建议继续当前方案，3 个月后复查。",
        visit_date=_seed_date(13),
        risk_level="常规问诊继续",
        detected_flags=[],
        referral_suggestion="暂无需转诊，继续基层慢病管理。",
        safety_note="血压控制达标，继续当前管理方案，定期随访。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept",
        review_note="维持现有方案。",
        reviewed_by_doctor_id="DR-002",
        reviewed_by_doctor_name="李敏华",
        reviewed_at=_doctor_dt(7),
        created_at=_utc_dt(7, hour=9, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-007 王思琪 — 5岁女童，中高风险高热
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-007",
        age_snapshot="5",
        gender_snapshot="女",
        special_population="儿童",
        chief_complaint="持续高热 2 天，伴咽痛",
        present_illness="2 天前开始发热，最高 40.1℃，口服美林后体温可退，数小时后再次升高，伴咽痛、拒食。",
        past_history="既往体健，否认惊厥史。",
        allergy_history="头孢克肟皮疹史。",
        medication_history="美林退热药（家属自行使用）。",
        vital_signs="T 39.8℃，P 128 次/分，RR 28 次/分，SpO2 97%",
        chronic_tags=["急性上呼吸道感染", "高热观察"],
        doctor_note="建议完善血常规及 CRP，排除细菌感染，关注精神状态。",
        visit_date=_seed_date(4),
        risk_level="中高风险保守评估",
        detected_flags=["持续高热", "发热", "咽痛"],
        referral_suggestion="建议密切观察，若精神状态变差或体温持续不降，升级转诊。",
        safety_note="持续高热儿童（≥39℃），需关注热性惊厥风险及感染进展。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="pending",
        review_disposition="",
        review_note="",
        reviewed_by_doctor_id="",
        reviewed_by_doctor_name="",
        reviewed_at=None,
        created_at=_utc_dt(1, hour=15, minute=30),
    ),

    # ------------------------------------------------------------------
    # P-008 张伟 — 58岁男性，低风险糖尿病复诊
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-008",
        age_snapshot="58",
        gender_snapshot="男",
        special_population="",
        chief_complaint="糖尿病慢病复诊，查血糖",
        present_illness="规律服用二甲双胍，近三月空腹血糖控制在 7.2～8.5 mmol/L，餐后偶有 12 mmol/L。",
        past_history="2 型糖尿病 8 年，高脂血症 3 年。",
        allergy_history="磺胺类药物过敏史。",
        medication_history="二甲双胍 0.5 g 每日两次，阿托伐他汀 20 mg 每晚一次。",
        vital_signs="BP 130/82 mmHg，P 74 次/分，SpO2 97%，空腹血糖 7.8 mmol/L",
        chronic_tags=["2 型糖尿病", "高脂血症", "慢病管理"],
        doctor_note="血糖控制基本达标，建议维持当前方案，6 个月复查糖化血红蛋白。",
        visit_date=_seed_date(12),
        risk_level="常规问诊继续",
        detected_flags=[],
        referral_suggestion="暂无需转诊，继续基层慢病管理。",
        safety_note="血糖控制基本达标，继续当前管理，定期复查。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept",
        review_note="血糖控制良好，维持方案。",
        reviewed_by_doctor_id="DR-001",
        reviewed_by_doctor_name="张明华",
        reviewed_at=_doctor_dt(6),
        created_at=_utc_dt(6, hour=10, minute=30),
    ),

    # ------------------------------------------------------------------
    # P-009 李秀英 — 78岁女性，中风险头晕
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-009",
        age_snapshot="78",
        gender_snapshot="女",
        special_population="老人",
        chief_complaint="头晕、乏力 1 周",
        present_illness="近 1 周无明显诱因出现头晕，行走不稳，乏力明显，偶有眼前发黑。无肢体麻木及抽搐。",
        past_history="有腔隙性脑梗死病史 2 年（未遗留明显后遗症），否认高血压、糖尿病病史。",
        allergy_history="否认药物过敏史。",
        medication_history="阿司匹林 100 mg 每日一次。",
        vital_signs="BP 118/72 mmHg，P 68 次/分，SpO2 96%，随机血糖 5.6 mmol/L",
        chronic_tags=["脑梗死后遗症", "头晕待查"],
        doctor_note="建议完善颈动脉超声及头部 CT，排除新发脑血管事件。",
        visit_date=_seed_date(5),
        risk_level="中风险建议医生复核",
        detected_flags=["头晕"],
        referral_suggestion="建议完善检查后，若有新发脑梗证据，建议转诊神经内科。",
        safety_note="老年头晕患者伴既往脑梗史，需排除再发或新发脑血管事件。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept_with_edits",
        review_note="已开具颈动脉超声及头部 CT 检查申请，建议家属陪同患者尽快完成检查取结果复诊。",
        reviewed_by_doctor_id="DR-002",
        reviewed_by_doctor_name="李敏华",
        reviewed_at=_doctor_dt(2, hour=11, minute=0),
        created_at=_utc_dt(2, hour=10, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-010 孙浩宇 — 52岁男性，高风险呼吸困难
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-010",
        age_snapshot="52",
        gender_snapshot="男",
        special_population="",
        chief_complaint="呼吸困难伴胸闷 5 天",
        present_illness="5 天前受凉后出现咳嗽、咳白色粘痰，渐出现活动后呼吸困难，夜间尚能平卧，伴轻度胸闷。",
        past_history="高血压 5 年，吸烟 30 年（每日约 20 支），否认哮喘病史。",
        allergy_history="否认药物过敏史。",
        medication_history="硝苯地平控释片 30 mg 每日一次。",
        vital_signs="BP 142/88 mmHg，P 98 次/分，RR 22 次/分，SpO2 92%（未吸氧）",
        chronic_tags=["呼吸困难", "高血压", "吸烟史"],
        doctor_note="建议完善胸片及心电图，排除肺部感染及心脏问题。",
        visit_date=_seed_date(4),
        risk_level="高风险优先评估",
        detected_flags=["呼吸困难", "胸闷", "气促"],
        referral_suggestion="建议转诊上级医院，行胸部 CT 及心脏彩超评估。",
        safety_note="中年男性伴呼吸困难、胸闷及长期吸烟史，SpO2 92%，需排除肺部感染、心功能不全及肺栓塞。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="pending",
        review_disposition="",
        review_note="",
        reviewed_by_doctor_id="",
        reviewed_by_doctor_name="",
        reviewed_at=None,
        created_at=_utc_dt(1, hour=9, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-011 周莉 — 30岁孕妇，常规低风险
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-011",
        age_snapshot="30",
        gender_snapshot="女",
        special_population="孕妇",
        chief_complaint="孕 28 周常规产检",
        present_illness="孕 28 周常规产检，无头晕头痛，无腹痛阴道出血，胎动正常。",
        past_history="孕 2 产 1，首胎顺产。孕早期无特殊异常。",
        allergy_history="无明确过敏史。",
        medication_history="孕 12 周起补充铁剂及复合维生素。",
        vital_signs="BP 118/76 mmHg，P 78 次/分，SpO2 98%",
        chronic_tags=["宫内孕 28 周", "常规产检"],
        doctor_note="产检未见明显异常，继续当前孕期管理。",
        visit_date=_seed_date(6),
        risk_level="常规问诊继续",
        detected_flags=[],
        referral_suggestion="暂无需转诊，常规产检管理。",
        safety_note="孕 28 周产检无特殊异常，继续常规孕期管理。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="reviewed",
        review_disposition="accept",
        review_note="产检情况良好，告知孕妇计数胎动方法。",
        reviewed_by_doctor_id="DR-001",
        reviewed_by_doctor_name="张明华",
        reviewed_at=_doctor_dt(3, hour=14, minute=0),
        created_at=_utc_dt(3, hour=13, minute=0),
    ),

    # ------------------------------------------------------------------
    # P-012 吴德福 — 82岁男性，中风险COPD发热
    # ------------------------------------------------------------------
    ConsultationModel(
        id=str(uuid4()),
        patient_id="P-012",
        age_snapshot="82",
        gender_snapshot="男",
        special_population="老人",
        chief_complaint="发热、咳嗽咳痰 3 天",
        present_illness="3 天前受凉后出现发热（最高 38.6℃），咳嗽、咳黄色粘痰，伴乏力和食欲下降。",
        past_history="慢性阻塞性肺疾病（COPD）10 年，长期使用吸入制剂。有冠心病史。",
        allergy_history="青霉素皮试阳性。",
        medication_history="沙美特罗氟替卡松吸入剂每日两次，硝酸异山梨酯片 10 mg 每日三次。",
        vital_signs="T 38.2℃，P 96 次/分，RR 24 次/分，SpO2 91%（未吸氧）",
        chronic_tags=["COPD", "冠心病", "发热待查"],
        doctor_note="考虑 COPD 急性加重可能性大，建议完善血常规及胸片，必要时升级抗生素。",
        visit_date=_seed_date(4),
        risk_level="中风险建议医生复核",
        detected_flags=["发热", "咳嗽", "呼吸困难"],
        referral_suggestion="若胸片提示肺部感染加重或 SpO2 持续下降，建议转诊呼吸科或急诊。",
        safety_note="高龄 COPD 患者出现发热及呼吸系统症状，SpO2 偏低，需警惕急性加重及肺部感染。",
        disclaimer="本评估结果仅供辅助参考，不替代执业医生的临床判断。",
        review_status="pending",
        review_disposition="",
        review_note="",
        reviewed_by_doctor_id="",
        reviewed_by_doctor_name="",
        reviewed_at=None,
        created_at=_utc_dt(1, hour=16, minute=0),
    ),
]


# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------

def seed_patients_full(session: Session) -> None:
    """Seed all patients (replaces the minimal default seed)."""
    repository = PatientRepository(session)
    if repository.count() > 0:
        return
    for patient in _SEED_PATIENTS:
        repository.add(patient)


def seed_consultations(session: Session) -> None:
    """Seed all consultation records."""
    existing = session.query(ConsultationModel).count()
    if existing > 0:
        return
    for consultation in _SEED_CONSULTATIONS:
        session.add(consultation)
    session.commit()
