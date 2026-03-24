# -*- coding: utf-8 -*-
"""
Edu-Auditor AI v6
실행: streamlit run app.py
"""
import os, datetime, io, textwrap
import streamlit as st
from dotenv import load_dotenv

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser
    from fpdf import FPDF
except ImportError as e:
    st.error(f"패키지 누락: {e}\npip install langchain-google-genai fpdf2"); st.stop()

from law_data import RAW_LAW_DATA

st.set_page_config(page_title="Edu-Auditor AI", page_icon="🏫", layout="wide", initial_sidebar_state="expanded")

# ============================================================
# PDF (마진 확대 + 긴 줄 자동 줄바꿈)
# ============================================================
class KoreanPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_margins(15, 15, 15)
        fp = os.path.join(os.environ.get("WINDIR","C:\\Windows"),"Fonts","malgun.ttf")
        fb = os.path.join(os.environ.get("WINDIR","C:\\Windows"),"Fonts","malgunbd.ttf")
        if os.path.exists(fp):
            self.add_font("mg","",fp); self.add_font("mg","B",fb if os.path.exists(fb) else fp); self._kr=True
        else: self._kr=False
    def _f(self,s="",sz=10):
        self.set_font("mg" if self._kr else "Helvetica",s,sz)

def make_pdf(title, body, date_str, footer=""):
    pdf = KoreanPDF(); pdf.add_page(); pdf.set_auto_page_break(True,20)
    pdf._f("B",14); pdf.cell(0,10,title,new_x="LMARGIN",new_y="NEXT",align="C")
    pdf._f("",8); pdf.cell(0,5,f"Edu-Auditor AI | {date_str}",new_x="LMARGIN",new_y="NEXT",align="C")
    pdf.line(15,pdf.get_y()+2,195,pdf.get_y()+2); pdf.ln(6)
    pdf._f("",9)
    for line in body.split("\n"):
        line = line.rstrip()
        if not line: pdf.ln(3); continue
        if any(line.startswith(p) for p in ["■","━","1.","2.","3.","4.","5."]):
            pdf._f("B",9); pdf.multi_cell(0,5,line); pdf._f("",9)
        else:
            pdf.multi_cell(0,5,line)
    if footer:
        pdf.ln(4); pdf.line(15,pdf.get_y(),195,pdf.get_y()); pdf.ln(3)
        pdf._f("",7); pdf.multi_cell(0,4,footer)
    buf=io.BytesIO(); pdf.output(buf); buf.seek(0); return buf.getvalue()

# ============================================================
# CSS (★ 상단 흰색 바 제거 + 전체 다크)
# ============================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap');

    /* ★ Streamlit 기본 헤더(흰색 바) 숨기기 */
    header[data-testid="stHeader"] { background: #0a0e1a !important; }
    div[data-testid="stToolbar"] { display: none !important; }
    div[data-testid="stDecoration"] { display: none !important; }

    .stApp { background: #0a0e1a; color: #e8ecf1; font-family: 'Noto Sans KR', sans-serif; }
    section[data-testid="stSidebar"] { background: #0f1420; border-right: 1px solid #1e293b; }
    section[data-testid="stSidebar"] * { color: #cbd5e1 !important; }
    section[data-testid="stSidebar"] .stButton button { color: #e2e8f0 !important; background: #1e293b !important; border: 1px solid #334155 !important; font-size: 0.82rem !important; text-align: left !important; }
    section[data-testid="stSidebar"] .stButton button:hover { background: #334155 !important; border-color: #60a5fa !important; }

    .hero { background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #2563eb 100%); padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 1.5rem; border: 1px solid #1e40af; box-shadow: 0 0 40px rgba(37,99,235,0.12); }
    .hero h1 { color: #f8fafc; margin: 0; font-size: 2rem; font-weight: 900; }
    .hero .sub { color: #93c5fd; margin: 0.4rem 0 0; font-size: 0.95rem; }
    .hero .tag { display: inline-block; background: rgba(255,255,255,0.1); color: #bfdbfe; padding: 3px 12px; border-radius: 20px; font-size: 0.75rem; margin-top: 0.6rem; margin-right: 0.3rem; }

    [data-testid="stMetric"] { background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1rem; }
    [data-testid="stMetricLabel"] { color: #9ca3af !important; } [data-testid="stMetricValue"] { color: #f3f4f6 !important; font-weight: 700 !important; } [data-testid="stMetricDelta"] { color: #60a5fa !important; }

    .rk { padding: 1.5rem; border-radius: 12px; text-align: center; font-weight: 800; font-size: 1.4rem; margin: 0.5rem 0; }
    .rk-g { background: #052e16; color: #4ade80; border: 2px solid #16a34a; text-shadow: 0 0 8px rgba(74,222,128,0.3); }
    .rk-y { background: #422006; color: #fbbf24; border: 2px solid #d97706; text-shadow: 0 0 8px rgba(251,191,36,0.3); }
    .rk-r { background: #450a0a; color: #f87171; border: 2px solid #dc2626; text-shadow: 0 0 8px rgba(248,113,113,0.3); }
    .rk-x { background: #1f2937; color: #9ca3af; border: 2px solid #374151; }

    .ans { background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.5rem 1.8rem; line-height: 1.9; color: #f1f5f9; font-size: 0.95rem; }
    .vf-p { background: #052e16; border: 1px solid #16a34a; padding: 1rem; border-radius: 10px; color: #86efac; line-height: 1.7; }
    .vf-w { background: #422006; border: 1px solid #d97706; padding: 1rem; border-radius: 10px; color: #fde68a; line-height: 1.7; }
    .vf-f { background: #450a0a; border: 1px solid #dc2626; padding: 1rem; border-radius: 10px; color: #fca5a5; line-height: 1.7; }
    .src { background: #0f172a; border-left: 3px solid #3b82f6; padding: 0.7rem 1rem; margin: 0.4rem 0; border-radius: 0 8px 8px 0; color: #d1d5db; font-size: 0.85rem; }
    .src b { color: #93c5fd; } .src small { color: #6b7280; }
    .si { background: #0f172a; padding: 0.8rem; border-radius: 8px; border: 1px solid #1e293b; margin: 0.5rem 0; font-size: 0.85rem; color: #cbd5e1; }

    .stTextInput input { background: #111827 !important; border: 1px solid #374151 !important; color: #f3f4f6 !important; border-radius: 8px !important; font-size: 1rem !important; }
    .stTextInput input::placeholder { color: #94a3b8 !important; opacity: 1 !important; }
    .stTextInput label { color: #d1d5db !important; }
    .stButton > button[kind="primary"] { background: linear-gradient(90deg, #1d4ed8, #2563eb) !important; border: none !important; font-weight: 700 !important; color: #fff !important; }
    .stDownloadButton button { background: #059669 !important; color: #fff !important; border: 1px solid #10b981 !important; font-weight: 700 !important; }
    hr { border-color: #1e293b !important; }
    details { background: #111827 !important; border: 1px solid #1f2937 !important; border-radius: 8px !important; }
    details summary { color: #d1d5db !important; }
    .disc { background: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 0.8rem 1rem; font-size: 0.8rem; color: #9ca3af; margin-top: 1rem; }
    .stMarkdown table { color: #d1d5db !important; } .stMarkdown th { background: #1e293b !important; color: #93c5fd !important; } .stMarkdown td { background: #111827 !important; border-color: #1f2937 !important; }
    .stTabs [data-baseweb="tab-list"] { background: #111827; border-radius: 8px; }
    .stTabs [data-baseweb="tab"] { color: #9ca3af !important; } .stTabs [aria-selected="true"] { color: #60a5fa !important; border-bottom-color: #2563eb !important; }
    .doc-box { background: #0f172a; border: 1px solid #1e293b; border-radius: 12px; padding: 1.5rem; color: #e2e8f0; line-height: 1.8; font-size: 0.9rem; white-space: pre-wrap; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# 프롬프트
# ============================================================
RAG_PROMPT = """당신은 학교 행정 계약·회계·인력 전문 AI 어드바이저 'Edu-Auditor'입니다.

[규칙] 제공된 법령만 근거. 금액은 추정가격(부가세 제외) 기준 명시. 답변 순서: ■ 결론 → ■ 실무 안내 → ■ 주의사항 → ■ 법적 근거

[참고 법령] {context}
[질문] {question}"""

VERIFY_PROMPT = """법령 인용 검증. [법령] {context} [답변] {answer}
형식: 검증결과: PASS/WARNING/FAIL | 정확인용: ... | 오류발견: ... | 신뢰도: 상/중/하"""

RISK_PROMPT = """학교 계약 법규 전문가. [법령] {context} [질문] {question}
형식: 리스크수준: GREEN/YELLOW/RED | 판단사유: (한 줄)"""

REPORT_PROMPT = """감사 리포트 작성. [질문] {question} [답변] {answer} [리스크] {risk} [검증] {verification} [일시] {date}

형식:
AI 계약 적정성 검토 결과서

검토 일시: {date}
검토 대상: (요약)

1. 적정성 판단 (결론, 리스크, 근거)
2. 적용 법령
3. 필수 이행 체크리스트
4. 감사 대비 포인트
5. 종합 결론

AI 자동 생성. 법적 효력 없음."""

DRAFT_PROMPT = """학교회계 품의서+겉공문 전문가. 실제 K-에듀파인 양식으로 작성.

[구매] 품목: {item_name} | 수량: {quantity} | 단가(부가세포함): {unit_price}원 | 목적: {purpose}
[법령] {context}

두 문서를 작성:

[문서 1] 겉공문

○○○○학교

수신  내부결재
(경유)
제목  {item_name} 구입

1. 관련: ○○○○학교-_____(___.___.___.)
2. {purpose}을(를) 위한 물품을 아래와 같이 구입하고자 합니다.
  가. 구입품목: {item_name}
  나. 수량: {quantity}
  다. 소요금액: (총액 계산)원(금 (한글금액) 정).  끝.

담당 _________ (직위) _________
협조자 행정실장 _________

[문서 2] 지출품의서

제목: {item_name} 구입
품의일자: {date}
금액: (총액)

< 예산현황 >
세부사업(목): _____
예산현액: _____원
집행액(본건포함): (총액)원
잔액: _____원

< 구입내역 >
순번 | 품명 | 수량 | 단가 | 금액
(품목별로 작성)
합계: (총액)원

집행마감일: {date} 기준 30일 이내

[AI 판단]
1. 계약방식 (추정가격 기준)
2. 견적서 (필요 매수)
3. S2B/나라장터 (공개 의무)
4. 우선구매 (해당 여부)
5. 주의사항

AI 초안. 학교 양식과 대조 후 수정 사용."""


# ============================================================
# 초기화
# ============================================================
@st.cache_resource
def get_llm():
    load_dotenv()
    k = os.getenv("GOOGLE_API_KEY")
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=k, temperature=0.1) if k else None

def p_risk(t):
    u=t.upper()
    if "GREEN" in u: return "GREEN","적법","rk-g","🟢"
    if "YELLOW" in u: return "YELLOW","주의","rk-y","🟡"
    if "RED" in u: return "RED","위반 가능","rk-r","🔴"
    return "GRAY","판단 불가","rk-x","⚪"
def p_verify(t):
    u=t.upper()
    if "PASS" in u: return "PASS","vf-p"
    if "WARNING" in u: return "WARNING","vf-w"
    return "FAIL","vf-f"


# ============================================================
# ★ 예시 질문 콜백 함수
# ============================================================
def set_example(q):
    st.session_state["qi"] = q

# ============================================================
# 사이드바
# ============================================================
with st.sidebar:
    st.markdown("## 🏫 Edu-Auditor AI")
    st.markdown('<span style="color:#94a3b8;font-size:0.85rem;">학교 계약·회계·인력 지능형 어드바이저</span>', unsafe_allow_html=True)
    st.divider()
    st.markdown("#### 💡 예시 질문 (클릭하여 입력)")
    for q in [
        "코딩용 태블릿 30대를 1,200만원에 수의계약으로 구매할 수 있나요?",
        "500만원 이하 물품 구매 시 견적서를 몇 개 받아야 하나요?",
        "3,500만원짜리 피아노 구매 절차를 알려주세요.",
        "분할발주가 왜 안 되나요?",
        "여성기업 제품은 수의계약이 가능한가요?",
        "외부강사 초빙 시 필요한 서류와 절차는?",
        "강사료 세금(원천징수)은 어떻게 처리하나요?",
        "체험학습 버스 임차도 S2B에서 해야 하나요?",
    ]:
        st.button(q, key=f"e_{hash(q)}", use_container_width=True, on_click=set_example, args=(q,))

    st.divider()
    st.markdown("#### 📊 탑재 데이터")
    st.markdown("""<div class="si"><b>1.</b> 지방계약법 시행령<br><b>2.</b> 학교회계 재무회계 규칙<br><b>3.</b> 교육부 계약실무편람<br><b>4.</b> S2B 학교장터 기준<br><b>5.</b> 초·중등교육법<br><b>6.</b> 학교시설사업 촉진법<br><b>7.</b> 강사수당·용역 인력 규정<br><b>8.</b> 체험활동·안전 계약<br><b>9.</b> 금액별 절차 요약표<br><b>10.</b> FAQ<br><small style="color:#64748b;">출처: 법제처, 교육부, 행안부</small></div>""", unsafe_allow_html=True)
    st.markdown("#### ⚙️ 기술 스택")
    st.markdown("""<div class="si"><b>LLM:</b> Gemini 2.5 Flash<br><b>Framework:</b> LangChain LCEL<br><b>Verification:</b> Self-RAG<br><b>Output:</b> 감사리포트 PDF + 품의서 PDF</div>""", unsafe_allow_html=True)


# ============================================================
# 메인
# ============================================================
st.markdown("""<div class="hero"><h1>🏫 Edu-Auditor AI</h1><p class="sub">공공데이터 교차 분석 기반 · 학교 계약·회계·인력 행정 지능형 어드바이저</p><span class="tag">📚 교육 법령 10종</span><span class="tag">🛡️ Self-RAG</span><span class="tag">📄 감사 리포트</span><span class="tag">📝 품의서 자동 생성</span></div>""", unsafe_allow_html=True)

c1,c2,c3,c4 = st.columns(4)
with c1: st.metric("📚 법령","10종","물품+용역+강사")
with c2: st.metric("🔍 분석","RAG","교차 추론")
with c3: st.metric("🛡️ 검증","Self-RAG","역검증")
with c4: st.metric("📝 자동화","품의서+리포트","PDF 출력")

st.divider()
tab1, tab2 = st.tabs(["🔍 법령 분석 · 리스크 판단", "📝 품의서 초안 자동 생성"])

# ============================================================
# 탭 1
# ============================================================
with tab1:
    user_query = st.text_input("🔎 계약·회계·인력 관련 질문을 입력하세요", placeholder="예: 초등학교에서 태블릿 30대를 수의계약으로 구매할 수 있나요?", key="qi")
    run = st.button("📋 분석 시작", type="primary", use_container_width=True, key="ba")

    if run and user_query:
        llm=get_llm()
        if not llm: st.error("API 키 없음!"); st.stop()
        ctx=RAW_LAW_DATA

        rc,ac=st.columns([1,3])
        with rc:
            st.markdown("#### 🚦 법적 리스크")
            with st.spinner("판단 중..."):
                rr=(ChatPromptTemplate.from_template(RISK_PROMPT)|llm|StrOutputParser()).invoke({"context":ctx,"question":user_query})
                _,lb,css,em=p_risk(rr)
                st.markdown(f'<div class="rk {css}">{em} {lb}</div>',unsafe_allow_html=True)
                for ln in rr.split("\n"):
                    if "사유" in ln: st.caption(ln.split(":",1)[-1].strip() if ":" in ln else ln); break
        with ac:
            st.markdown("#### 📋 Edu-Auditor AI 답변")
            with st.spinner("법령 분석 중..."):
                ans=(ChatPromptTemplate.from_template(RAG_PROMPT)|llm|StrOutputParser()).invoke({"context":ctx,"question":user_query})
            st.markdown(f'<div class="ans">{ans}</div>',unsafe_allow_html=True)

        st.divider()
        vc,sc=st.columns(2)
        with vc:
            st.markdown("#### 🛡️ Self-RAG 역검증")
            with st.spinner("검증 중..."):
                vr=(ChatPromptTemplate.from_template(VERIFY_PROMPT)|llm|StrOutputParser()).invoke({"context":ctx,"answer":ans})
            _,vcss=p_verify(vr)
            st.markdown(f'<div class="{vcss}">{vr}</div>',unsafe_allow_html=True)
        with sc:
            st.markdown("#### 📎 참조 법령")
            for i,(l,a,s) in enumerate([("지방계약법 시행령","제25·26·30조","법제처"),("학교회계 재무회계 규칙","제15~18조","법제처"),("교육부 계약실무편람","물품+용역+강사","교육부"),("S2B 학교장터","금액별 방식","행안부"),("강사수당·인력 규정","초빙절차·세금","교육부"),("초·중등교육법","제30조의2~3","법제처")],1):
                st.markdown(f'<div class="src"><b>[{i}] {l}</b><br>📌 {a}<br><small>출처: {s}</small></div>',unsafe_allow_html=True)

        st.divider()
        st.markdown("#### 📄 AI 감사 리포트")
        with st.spinner("리포트 생성 중..."):
            now=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            rpt=(ChatPromptTemplate.from_template(REPORT_PROMPT)|llm|StrOutputParser()).invoke({"question":user_query,"answer":ans,"risk":rr,"verification":vr,"date":now})
        with st.expander("📋 미리보기",expanded=False): st.text(rpt)
        pdf_b=make_pdf("AI 계약 적정성 검토 결과서",rpt,now,"※ AI 자동 생성 참고자료. 법적 효력 없음.")
        st.download_button("📥 감사 리포트 PDF 다운로드",pdf_b,f"감사리포트_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.pdf","application/pdf",use_container_width=True)
        st.markdown('<div class="disc">⚠️ Edu-Auditor AI는 보조 조언 도구이며 법적 결정권자가 아닙니다.</div>',unsafe_allow_html=True)

    elif not user_query:
        st.markdown("---")
        st.markdown("### 📊 계약 금액별 처리 절차")
        st.markdown("""
| 추정가격 | 계약 방식 | 견적서 | 플랫폼 |
|---|---|---|---|
| 200만원 미만 | 수의계약(1인) | 1인 | 자체 |
| 200만~500만원 | 수의계약(1인) | 1인 | S2B 공개 |
| 500만~2,000만원 | 수의계약(2인+) | **2인 이상** | S2B |
| 2,000만~5,000만원 | 2인 수의 | 2인 이상 | S2B |
| 5,000만~7,000만원 | 입찰 | 공고 | S2B |
| 7,000만원 초과 | 입찰 | 공고 | 나라장터 |
| **개인 강사 초빙** | **수당 지급** | **불필요** | **S2B 불필요** |
""")

# ============================================================
# 탭 2
# ============================================================
with tab2:
    st.markdown("### 📝 지출품의서 + 겉공문 초안 자동 생성")
    st.markdown("구매 정보를 입력하면 **실제 K-에듀파인 양식**에 맞춘 품의서와 겉공문을 자동 생성합니다.")
    st.divider()
    d1,d2=st.columns(2)
    with d1:
        item_name=st.text_input("📦 품목명",placeholder="예: 접이식 폴딩박스, 소프트발리볼 8호",key="di")
        quantity=st.text_input("📊 수량",placeholder="예: 폴딩박스 7개, 발리볼 8개",key="dq")
    with d2:
        unit_price=st.text_input("💰 예상 단가 (부가세 포함)",placeholder="예: 폴딩박스 16,800원, 발리볼 22,800원",key="dp")
        purpose=st.text_input("📋 구매 목적",placeholder="예: 학교스포츠클럽 활동을 위한 물품",key="du")

    if st.button("📝 품의서 초안 생성",type="primary",use_container_width=True,key="bd"):
        if not all([item_name,quantity,unit_price,purpose]): st.warning("모든 항목 입력 필요")
        else:
            llm=get_llm()
            if not llm: st.error("API 키 없음!"); st.stop()
            with st.spinner("품의서+겉공문 생성 중..."):
                now=datetime.datetime.now().strftime("%Y-%m-%d")
                draft=(ChatPromptTemplate.from_template(DRAFT_PROMPT)|llm|StrOutputParser()).invoke({"item_name":item_name,"quantity":quantity,"unit_price":unit_price,"purpose":purpose,"context":RAW_LAW_DATA,"date":now})
            st.markdown("#### 📄 생성된 품의서 + 겉공문")
            st.markdown(f'<div class="doc-box">{draft}</div>',unsafe_allow_html=True)
            st.divider()
            pdf_b=make_pdf("학교회계 지출품의서 (AI 초안)",draft,now,"※ AI 초안. 학교 양식과 대조 후 수정 사용.")
            st.download_button("📥 품의서 PDF 다운로드",pdf_b,f"품의서_{datetime.datetime.now().strftime('%Y%m%d')}.pdf","application/pdf",use_container_width=True)
            st.markdown('<div class="disc">⚠️ AI 초안입니다. 학교 내부 양식과 대조하여 수정 후 사용하세요.</div>',unsafe_allow_html=True)
