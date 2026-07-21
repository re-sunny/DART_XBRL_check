import os
import re
from xml.etree import ElementTree as ET
import pandas as pd
from typing import Dict, List, Any, Tuple

# Standard K-IFRS Taxonomy labels in Korean
TAG_MAP = {
    # 1. Assets (자산)
    'Assets': '자산총계',
    'CurrentAssets': '유동자산',
    'NonCurrentAssets': '비유동자산',
    'NoncurrentAssets': '비유동자산',
    'CashAndCashEquivalents': '현금및현금성자산',
    'Cash': '현금',
    'FinancialAssets': '금융자산',
    'TradeAndOtherReceivables': '매출채권및기타채권',
    'TradeReceivables': '매출채권',
    'OtherReceivables': '기타채권',
    'Inventories': '재고자산',
    'CurrentPrepaidExpenses': '유동선급비용',
    'PrepaidExpenses': '선급비용',
    'OtherCurrentAssets': '기타유동자산',
    'PropertyPlantAndEquipment': '유형자산',
    'IntangibleAssetsAndGoodwill': '무형자산및영업권',
    'IntangibleAssetsOtherThanGoodwill': '무형자산',
    'IntangibleAssets': '무형자산',
    'Goodwill': '영업권',
    'InvestmentProperty': '투자부동산',
    'InvestmentsInSubsidiariesJointVenturesAndAssociates': '종속기업, 관계기업 및 공동기업 투자',
    'InvestmentAccountedForUsingEquityMethod': '지분법적용투자주식',
    'DeferredTaxAssets': '이연법인세자산',
    'OtherNonCurrentAssets': '기타비유동자산',
    'RightofuseAssets': '사용권자산',
    
    # 2. Liabilities (부채)
    'Liabilities': '부채총계',
    'CurrentLiabilities': '유동부채',
    'NonCurrentLiabilities': '비유동부채',
    'NoncurrentLiabilities': '비유동부채',
    'TradeAndOtherPayables': '매입채무및기타채무',
    'TradePayables': '매입채무',
    'OtherPayables': '기타채무',
    'ShortTermBorrowings': '단기차입금',
    'CurrentPortionOfNonCurrentBorrowings': '유동성장기부채',
    'CurrentTaxLiabilities': '당기법인세부채',
    'OtherCurrentLiabilities': '기타유동부채',
    'LongTermBorrowings': '장기차입금',
    'BondsIssued': '사채',
    'DeferredTaxLiabilities': '이연법인세부채',
    'Provisions': '충당부채',
    'OtherLongtermProvisions': '장기충당부채',
    'OtherNonCurrentLiabilities': '기타비유동부채',
    'DefinedBenefitObligationAtPresentValue': '확정급여채무 현재가치',
    'NetDefinedBenefitLiability': '순확정급여부채',
    'EquityAndLiabilities': '부채와자본총계',
    
    # 3. Equity (자본)
    'Equity': '자본총계',
    'EquityAttributableToOwnersOfParent': '지배기업소유주지분',
    'IssuedCapital': '납입자본금',
    'IssuedCapitalOfCommonStock': '보통주자본금',
    'IssuedCapitalOfPreferredStock': '우선주자본금',
    'SharePremium': '주식발행초과금',
    'RetainedEarnings': '이익잉여금 합계',
    'RetainedEarningsBeforeAppropriationsAccumulatedDeficitBeforeDisposition': '처분전이익잉여금(미처리결손금)',
    'TreasuryShares': '자기주식',
    'OtherCapitalComponents': '기타자본항목',
    'NoncontrollingInterests': '비지배지분',
    
    # 4. Income / Expense (손익/비용)
    'Revenue': '순매출액',
    'CostOfSales': '매출원가',
    'GrossProfit': '매출총이익',
    'ResearchAndDevelopmentExpense': '연구개발비',
    'SellingGeneralAndAdministrativeExpense': '판매비와관리비',
    'SellingGeneralAdministrativeExpenses': '판매비와관리비',
    'TotalSellingGeneralAdministrativeExpenses': '판매비와관리비 총액',
    'ProfitLossFromOperatingActivities': '영업이익',
    'OperatingIncomeLoss': '영업이익',
    'FinanceIncome': '금융수익',
    'InterestIncome': '이자수익',
    'FinanceCosts': '금융비용',
    'InterestExpense': '이자비용',
    'InterestExpenseFinanceExpense': '이자비용',
    'ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod': '지분법 손익',
    'ProfitLossBeforeTax': '법인세비용차감전순이익',
    'IncomeTaxExpense': '법인세비용',
    'IncomeTaxExpenseContinuingOperations': '법인세비용 (계속영업)',
    'ProfitLoss': '당기순이익',
    'ProfitLossAttributableToOwnersOfParent': '당기순이익(지배기업 소유주)',
    'ProfitLossAttributableToNoncontrollingInterests': '당기순이익(비지배지분)',
    'ComprehensiveIncome': '당기총포괄손익',
    'ComprehensiveIncomeAttributableToOwnersOfParent': '포괄손익(지배기업 소유주 몫)',
    'ComprehensiveIncomeAttributableToNoncontrollingInterests': '포괄손익(비지배지분 몫)',
    'BasicEarningsLossPerShare': '기본주당이익',
    'DilutedEarningsLossPerShare': '희석주당이익',
    
    # 5. Expenses by Nature & Cash Flows & Adjustments
    'EmployeeBenefits': '복리후생비',
    'EmployeeBenefitsExpense': '종업원급여비용(총인건비)',
    'SalariesWages': '급여',
    'DepreciationExpense': '감가상각비',
    'AmortisationExpense': '무형자산상각비',
    'OutsourcingExpenses': '외주가공비',
    'OutsourcingExpensesSellingGeneralAdministrativeExpenses': '지급수수료(외주비)',
    'AdvertisingExpenses': '광고선전비',
    'AdvertisingExpensesSellingGeneralAdministrativeExpenses': '광고선전비(판관비)',
    'CommissionsSellingGeneralAdministrativeExpenses': '지급수수료 (판관비)',
    'FreightExpensesSellingGeneralAdministrativeExpenses': '운반비 (판관비)',
    'SalesPromotionExpenses': '판매촉진비',
    'SalesPromotionExpensesSellingGeneralAdministrativeExpenses': '판매촉진비',
    'Donations': '기부금',
    'UtilitiesExpense': '유틸리티비',
    'PostemploymentBenefitExpenseDefinedBenefitPlans': '퇴직급여비용',
    'PostemploymentBenefitExpenseInProfitOrLoss': '퇴직급여비용',
    'ForeignExchangeGain': '외환차익',
    'ForeignExchangeLoss': '외환차손',
    'GainFromDerivatives': '파생상품관련이익',
    'LossesFromDerivatives': '파생상품관련손실',
    'GainsOnDisposalsOfPropertyPlantAndEquipment': '유형자산처분이익',
    'LossesOnDisposalsOfPropertyPlantAndEquipment': '유형자산처분손실',
    'AdjustmentsForDepreciationExpense': '감가상각비 조정',
    'AdjustmentsForAmortisationExpense': '무형자산상각비 조정',
    'AdjustmentsForDividendIncome': '배당금수익 조정',
    'AdjustmentsForFinanceCosts': '금융원가 조정',
    'AdjustmentsForFinanceIncome': '금융수익 조정',
    'AdjustmentsForIncomeTaxExpense': '법인세비용 조정',
    'AdjustmentsForIncreasedecreaseInAccruedExpenses': '미지급비용 조정',
    'AdjustmentsForBadDebtExpenses': '대손상각비 조정',
    'AdjustmentsForDecreaseIncreaseInPrepaidExpenses': '선급비용 조정',
    'AdjustmentsForLossesOnDispositionOfPropertyPlantAndEquipment': '유형자산처분손실 조정',
    'AdjustmentsForGainOnDispositionOfTangibleAssets': '유형자산처분이익 조정',
    'AdjustmentsForReconcileProfitLoss': '조정항목 합계',
    'AdjustmentsForReversalsOfInventories': '재고자산평가충당금환입 조정',
    'AdjustmentsForWritedownsOfInventories': '재고자산평가손실 조정',
    
    # 6. Cash Flows
    'CashFlowsFromUsedInOperatingActivities': '영업활동현금흐름',
    'CashFlowsFromUsedInInvestingActivities': '투자활동현금흐름',
    'CashFlowsFromUsedInFinancingActivities': '재무활동현금흐름',
    'CashFlowsFromUsedInOperations': '영업에서 창출된 현금',
    'IncreaseDecreaseInCashAndCashEquivalents': '현금및현금성자산의 순증감',
    'CashAndCashEquivalentsAtBeginningOfPeriodCf': '기초 현금',
    'CashAndCashEquivalentsAtEndOfPeriodCf': '분기말 현금',
    'DividendsPaid': '배당금지급',
    'InterestPaidClassifiedAsOperatingActivities': '이자 지급',
    'InterestReceivedClassifiedAsOperatingActivities': '이자 수취',
    'IncomeTaxesPaidRefundClassifiedAsOperatingActivities': '법인세 납부액',
    'AcquisitionOfTreasuryShares': '자기주식 취득으로 인한 현금 유출',
    'RepaymentsOfLongTermBorrowings': '장기차입금의 상환',
    'ProceedsFromLongTermBorrowings': '장기차입금의 차입',
}

# DART label XML의 정의보다 최우선하여 강제 적용할 레이블 오버라이드 사전
FORCE_OVERRIDE_MAP = {
    # 1. 종업원 급여 관련
    'SalariesWages': '급여',
    'EmployeeBenefitsExpense': '종업원급여비용(총인건비)',

    # 2. 감가상각비 / 감가상각 중복 (4개)
    'DepreciationExpense': '감가상각비',
    'DepreciationExpenseSellingGeneralAdministrativeExpenses': '감가상각비(판관비)',
    'DepreciationPropertyPlantAndEquipment': '[주석] 유형자산 감가상각비',
    'DepreciationRightofuseAssets': '[주석] 사용권자산 감가상각비',
    'AdjustmentsForDepreciationExpense': '[현금흐름] 감가상각비 조정',

    # 3. 무형자산상각비 중복 (3개)
    'AmortisationExpense': '무형자산상각비(총액)',
    'AmortisationExpenseSellingGeneralAdministrativeExpenses': '무형자산상각비(판관비)',
    'AmortisationIntangibleAssetsOtherThanGoodwill': '[주석] 영업권 외 무형자산 상각비',

    # 4. 광고선전비 / 판매촉진비 중복 (각 2개)
    'AdvertisingExpenses': '광고선전비',
    'AdvertisingExpensesSellingGeneralAdministrativeExpenses': '광고선전비(판관비)',
    'SalesPromotionExpenses': '판매촉진비',
    'SalesPromotionExpensesSellingGeneralAdministrativeExpenses': '판매촉진비(판관비)',

    # 5. 퇴직급여 중복 (4개)
    'ProvisionForSeveranceIndemnities': '퇴직급여(손익)',
    'AdjustmentsForProvisionForSeveranceIndemnities': '[현금흐름] 퇴직급여 조정',
    'PostemploymentBenefitExpenseInProfitOrLoss': '[주석] 퇴직급여비용',
    'KeyManagementPersonnelCompensationPostemploymentBenefits': '[주석] 경영진 퇴직급여',

    # 6. 단기차입금 중복 (4개)
    'CurrentLoansReceivedOfCurrentLiabilities': '단기차입금',
    'CurrentLoansReceivedOfDisclosureOfDetailedInformationAboutBorrowings': '[주석] 단기차입금 상세',
    'CurrentLoansReceivedOfDisclosureOfDetailedInformation': '[주석] 단기차입금 상세',
    'CurrentLoansReceivedOfDisclosureOfDetailedInformation...': '[주석] 단기차입금 상세',
    'CurrentLoansReceivedOfFinancialLiabilities': '[주석] 금융부채 범주별 단기차입금',
    'udf_BS_2025373845552OfCurrentLiabilities': '단기차입금(사용자정의)',

    # 7. 기타, 무형자산 중복 (2개)
    'IncreaseDecreaseThroughOtherChangesIntangibleAssetsAndGoodwill': '[주석] 무형자산 및 영업권 기타 변동',
    'IncreaseDecreaseThroughOtherChangesIntangibleAssetsOtherThanGoodwill': '[주석] 영업권 외 무형자산 기타 변동',

    # 8. 분기순이익 / 당기순이익 중복 (4개)
    'ProfitLoss': '분기순이익',
    'ProfitLossAttributableToOwnersOfParent': '지배기업 소유주귀속 순이익',
    'ProfitLossAttributableToNoncontrollingInterests': '비지배지분귀속 순이익',
    'ProfitLossAttributableToOrdinaryEquityHolders': '희석효과를 포함한 보통주에 귀속되는 분기순이익',

    # 9. 기타 소수 중복 항목
    'ForeignExchangeGain': '외환차익',
    'ForeignExchangeLoss': '외환차손',
    'InterestExpenseOnLeaseLiabilitiesCashOutflowFromOperatingActivities': '[주석] 리스부채 이자지급액(영업활동)',
}

# Translate dimension members to Korean for presentation
MEMBER_MAP = {
    'ConsolidatedMember': '연결',
    'SeparateMember': '별도',
    'BusinessSegmentAMember': '사업부문 A',
    'BusinessSegmentBMember': '사업부문 B'
}

# label-ko.xml에 없을 때 2차로 조회할 커스텀 회계 용어 사전
CUSTOM_LABEL_DICT = {
    # 1. BS (재무상태표)
    "CurrentAssets": "유동자산",
    "NoncurrentAssets": "비유동자산",
    "NonCurrentAssets": "비유동자산",
    "CurrentLiabilities": "유동부채",
    "NoncurrentLiabilities": "비유동부채",
    "NonCurrentLiabilities": "비유동부채",
    "Assets": "자산총계",
    "Liabilities": "부채총계",
    "Equity": "자본총계",
    "EquityAndLiabilities": "부채와자본총계",
    "CurrentPrepaidExpenses": "유동선급비용",
    "CurrentTaxLiabilities": "당기법인세부채",
    "CurrentInventoriesInTransit": "미착품",
    "CurrentLoansReceivedOfCurrentLiabilities": "단기차입금",
    "ContractLiabilities": "계약부채",
    "CurrentAdvances": "선수금",
    "CurrentBondsIssuedAndCurrentPortion": "유동성사채",
    "CurrentBondsIssuedAndCurrentPortionOfNonCurrentLiabilities": "유동성사채",
    "CurrentInventoriesHeldForSale": "제품 및 상품",
    "ElementsOfOtherStockholdersEquity": "기타자본구성요소",
    "DeferredTaxAssets": "이연법인세자산",
    "DeferredTaxLiabilities": "이연법인세부채",
    "DefinedBenefitObligationAtPresentValue": "확정급여채무 현재가치",
    "FinancialAssetsAtFairValue": "공정가치측정 금융자산",
    "FinancialLiabilitiesAtFairValue": "공정가치측정 금융부채",
    "FinancialLiabilities": "금융부채",
    "Inventories": "재고자산",
    "InvestmentAccountedForUsingEquityMethod": "지분법적용투자주식",
    "InvestmentsInSubsidiariesJointVenturesAndAssociates": "종속기업, 관계기업 및 공동기업 투자",
    "IssuedCapital": "납입자본금",
    "IssuedCapitalOfCommonStock": "보통주자본금",
    "IssuedCapitalOfPreferredStock": "우선주자본금",
    "NoncurrentFinancialAssetsAtFairValueThroughProfitOrLoss": "비유동 당기손익-공정가치측정 금융자산",
    "NoncurrentInvestmentsInEquityInstruments": "비유동 기타포괄손익-공정가치측정 금융자산",
    "NoncurrentPortionOfNoncurrentLoansReceived": "장기차입금 (비유동)",
    "NoncurrentRecognisedAssetsDefinedBenefitPlan": "순확정급여자산",
    "LiabilitiesDefinedBenefitPlan": "순확정급여부채",
    "NoncontrollingInterests": "비지배지분",
    "OtherCurrentAssets": "기타유동자산",
    "OtherCurrentLiabilities": "기타유동부채",
    "OtherCurrentPayables": "미지급금 (유동)",
    "OtherFinancialAssets": "기타금융자산",
    "OtherFinancialLiabilities": "기타금융부채",
    "OtherCapitalAdjustments": "기타자본조정",
    "OtherLongtermProvisions": "장기충당부채",
    "OtherNoncurrentAssets": "기타비유동자산",
    "OtherNoncurrentLiabilities": "기타비유동부채",
    "OtherNoncurrentPayables": "장기미지급금",
    "OtherProvisions": "기타충당부채",
    "OtherShorttermProvisions": "기타유동충당부채",
    "PlanAssetsAtFairValue": "사외적립자산의 공정가치",
    "ReserveOfExchangeDifferencesOnTranslation": "해외사업장환산외환차이",
    "ReserveOfGainsAndLossesFromInvestmentsInEquityInstruments": "기타포괄손익-공정가치금융자산평가손익",
    "ReserveOfRemeasurementsOfDefinedBenefitPlans": "순확정급여부채(자산) 재측정요소",
    "RetainedEarnings": "이익잉여금 합계",
    "RetainedEarningsBeforeAppropriations": "미처분이익잉여금",
    "RightofuseAssets": "사용권자산",
    "SharePremium": "주식발행초과금",
    "ShortTermOtherPayables": "단기 미지급금",
    "ShortTermOtherReceivablesNet": "단기 미수금",
    "ShortTermWithholdings": "단기 예수금",
    "ShorttermDepositsNotClassifiedAsCashEquivalents": "단기금융상품",
    "StatutoryReserve": "법정적립금",
    "VoluntaryReserves": "임의적립금",
    "TradeAndOtherCurrentPayablesToTradeSuppliers": "매입채무",
    "TreasuryShares": "자기주식",
    "AccrualsClassifiedAsCurrent": "유동 미지급비용",

    # 2. IS (손익계산서)
    "Revenue": "순매출액",
    "CostOfSales": "매출원가",
    "GrossProfit": "매출총이익",
    "OperatingIncomeLoss": "영업이익",
    "ProfitLossBeforeTax": "법인세비용차감전순이익",
    "ProfitLoss": "당기순이익",
    "ComprehensiveIncome": "당기총포괄손익",
    "ComprehensiveIncomeAttributableToNoncontrollingInterests": "포괄손익(비지배지분 몫)",
    "ComprehensiveIncomeAttributableToOwnersOfParent": "포괄손익(지배기업 소유주 몫)",
    "ComprehensiveIncomeGainsLossesEquityMethodSecurities": "관계기업 및 공동기업의 기타포괄손익누계액 지분",
    "EmployeeBenefits": "복리후생비",
    "SalariesWages": "급여",
    "EmployeeBenefitsExpense": "종업원급여비용(총인건비)",
    "SalesFairValueMeasurementAssets": "공정가치 측정 자산의 매도",
    "PurchasesFairValueMeasurementAssets": "공정가치 측정 자산의 매입",
    "RawMaterialsAndConsumablesUsed": "원재료 등의 사용액 및 상품 매입액",
    "ProfitLossAttributableToNoncontrollingInterests": "당기순이익(비지배지분)",
    "ProfitLossAttributableToOwnersOfParent": "당기순이익(지배기업 소유주)",
    "ProfitLossAttributableToOrdinaryEquityHolders": "보통주 귀속 순이익",
    "ProvisionForSeveranceIndemnities": "퇴직급여",
    "CommissionsSellingGeneralAdministrativeExpenses": "지급수수료 (판관비)",
    "Donations": "기부금",
    "DividendIncomeNonOperating": "배당금수익 (영업외수익)",
    "DilutedEarningsLossPerShare": "희석주당이익",
    "BasicEarningsLossPerShare": "기본주당이익",
    "DepreciationExpense": "감가상각비",
    "DepreciationPropertyPlantAndEquipment": "유형자산 감가상각비",
    "DepreciationRightofuseAssets": "사용권자산 감가상각비",
    "DepreciationExpenseSellingGeneralAdministrativeExpenses": "감가상각비 (판관비)",
    "ExpenseByNature": "성격별 비용 합계",
    "FinanceCosts": "금융비용",
    "FinanceIncome": "금융수익",
    "ForeignExchangeGain": "외환차익",
    "ForeignExchangeLoss": "외환차손",
    "FreightExpensesSellingGeneralAdministrativeExpenses": "운반비 (판관비)",
    "GainFromDerivatives": "파생상품관련이익",
    "LossesFromDerivatives": "파생상품관련손실",
    "GainsLossesOnCashFlowHedgesNetOfTax": "현금흐름위험회피 평가손익 (세후)",
    "GainsLossesOnExchangeDifferencesOnTranslationNetOfTax": "해외사업장환산외환차이 (세후)",
    "GainsLossesRecognisedInOtherComprehensiveIncome": "기타포괄손익 인식 손익",
    "GainsLossesRecognisedInProfitOrLoss": "당기손익 인식 손익",
    "GainsOnDisposalsOfPropertyPlantAndEquipment": "유형자산처분이익",
    "LossesOnDisposalsOfPropertyPlantAndEquipment": "유형자산처분손실",
    "IncomeTaxExpenseContinuingOperations": "법인세비용 (계속영업)",
    "InterestExpenseFinanceExpense": "이자비용",
    "InterestIncomeFinanceIncome": "이자수익",
    "InterestExpenseForFinancialLiabilities": "상각후원가 측정 금융부채 이자비용",
    "InterestExpenseIncomeDefinedBenefitPlans": "확정급여제도 순이자비용(수익)",
    "InterestExpenseOnLeaseLiabilities": "리스부채 이자비용",
    "InterestExpenseOnOtherFinancialLiabilities": "기타 금융부채 이자비용",
    "InterestIncomeForFinancialAssetsMeasuredAtAmortisedCost": "상각후원가 측정 금융자산 이자수익",
    "InterestIncomeOnFinancialAssetsDesignatedAtFairValue": "당기손익-공정가치 측정 금융자산 이자수익",
    "KeyManagementPersonnelCompensation": "주요 경영진 보수",
    "LentIncome": "수입임대료",
    "MiscellaneousExpenses": "기타판관비",
    "MiscellaneousIncome": "기타수익",
    "MiscellaneousLosses": "기타비용",
    "OrdinaryDevelopmentExpenseSellingGeneralAdministrativeExpenses": "경상연구개발비",
    "OutsourcingExpensesSellingGeneralAdministrativeExpenses": "외주용역비/서비스비",
    "OtherExpenseByNature": "성격별 기타 비용",
    "OtherExpensesDefinedBenefitPlans": "확정급여제도 기타 비용",
    "OtherGains": "기타수익",
    "OtherLosses": "기타비용",
    "OtherComprehensiveIncome": "기타포괄손익",
    "PostemploymentBenefitExpenseDefinedBenefitPlans": "퇴직급여비용",
    "PostemploymentBenefitExpenseInProfitOrLoss": "퇴직급여비용",
    "SalesPromotionExpenses": "판매촉진비",
    "SalesPromotionExpensesSellingGeneralAdministrativeExpenses": "판매촉진비",
    "ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod": "지분법 손익",
    "TotalSellingGeneralAdministrativeExpenses": "판매비와관리비 총액",
    "UtilitiesExpense": "유틸리티비",

    # 3. CF (현금흐름표)
    "CashAndCashEquivalents": "기말 현금및현금성자산",
    "CashAndCashEquivalentsAtBeginningOfPeriodCf": "기초 현금",
    "CashAndCashEquivalentsAtEndOfPeriodCf": "분기말 현금",
    "CashFlowsFromUsedInOperatingActivities": "영업활동현금흐름",
    "CashFlowsFromUsedInInvestingActivities": "투자활동현금흐름",
    "CashFlowsFromUsedInFinancingActivities": "재무활동현금흐름",
    "CashFlowsFromUsedInOperations": "영업에서 창출된 현금",
    "IncreaseDecreaseInCashAndCashEquivalents": "현금및현금성자산의 순증감",
    "EffectOfExchangeRateChangesOnCashAndCashEquivalents": "외화환산으로 인한 현금의 변동",
    "AdjustmentsForAmortisationExpense": "무형자산상각비 조정",
    "AdjustmentsForAssetsLiabilitiesOfOperatingActivities": "영업활동 자산/부채 변동",
    "AdjustmentsForBadDebtExpenses": "대손상각비 조정",
    "AdjustmentsForDepreciationExpense": "감가상각비 조정",
    "AdjustmentsForDecreaseIncreaseInInventories": "재고자산의 감소(증가)",
    "AdjustmentsForDecreaseIncreaseInTradeAccountReceivable": "매출채권의 감소(증가)",
    "AdjustmentsForIncreaseDecreaseInTradeAccountPayable": "매입채무의 증가(감소)",
    "AcquisitionOfTreasuryShares": "자기주식 취득으로 인한 현금 유출",
    "DividendsPaidClassifiedAsFinancingActivities": "배당금 지급 (재무활동)",
    "InterestPaidClassifiedAsOperatingActivities": "이자 지급",
    "InterestReceivedClassifiedAsOperatingActivities": "이자 수취",
    "IncomeTaxesPaidRefundClassifiedAsOperatingActivities": "법인세 납부액",
    "NetDecreaseIncreaseInShortTermFinancialAssets": "단기 당기손익금융자산의 순증감",
    "NetDecreaseIncreaseInShortTermFinancialInstruments": "단기금융상품의 순증감",
    "PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities": "리스부채 원금 상환액",

    # 4. Note & Metadata (주석 및 메타데이터)
    "EntityCentralIndexKey": "기업 고유번호(CIK/DART 코드)",
    "StandardIndustryCode": "표준산업분류코드",
    "ConsolidatedAuditorIndentifcationCode": "연결감수인 식별코드",
    "SeparatedAuditorIndentifcationCode": "개별감수인 식별코드",
    "DocumentOrdinalYearNumberofFiscalYear": "사업연도 차수",
    "EntityRegistrantName": "회사명",
    "CorporateCode": "법인구분코드",
    "DocumentPeriodEndDate": "보고기간종료일",
    "DocumentPeriodStartDate": "보고기간시작일",
    "DocumentType": "보고서 종류",
    "EntityCommonStockSharesOutstanding": "보통주발행주식수",
    "DocumentTitle": "문서 제목",
    "NumberOfStockHolders": "주주수",
    "NumberOfEmployee": "종업원수",
    "AdjustedWeightedAverageShares": "가중평균희석유통보통주식수",
    "WeightedAverageShares": "가중평균유통보통주식수",
    "NumberOfSharesAuthorised": "발행할 주식 총수",
    "NumberOfSharesIssuedExcludingTreasuryShares": "소각 제외 발행주식수",
    "NumberOfSharesOutstanding": "배당받을 주식수",
    "NumberOfSharesOwned": "보유주식수",
    "ParValuePerShare": "주당 액면가액",
    "DividendsRateforOrdinarySharesPerShare": "보통주 주당 배당률",
    "CommitmentsAmount": "약정 금액",
    "StockOptions": "주식기준보상 (스톡옵션)",
    "NumberOfTreasurySharesAcquired": "자기주식 취득주식수",
    "SharesInEntityHeldByEntity": "자기주식수"
}

# 접두사(Prefix) 기반 유연한 계정과목 주석 매칭 룰
CUSTOM_LABEL_PREFIX_RULES = {
    # 1. 특수관계자 거래 관련
    "RevenueAndOthersRelatedPartyTransactions": "[주석] 특수관계자 매출 및 기타수익 합계",
    "LeaseAgreementsRelatedPartyTransactions": "[주석] 특수관계자 리스거래",
    "DeclaredDividendsPaymentRelatedPartyTransactions": "[주석] 특수관계자 배당금 지급",
    "PurchasesAndOthersRelatedPartyTransactionsOfDisclosureOfTransactionsBetweenRelatedPartiesTotalLineItems": "[주석] 특수관계자 매입 및 기타거래 합계",
    "PurchasesAndOthersRelatedPartyTransactionsOfDisclosureOfTransactionsBetweenRelatedPartiesLineItems": "[주석] 특수관계자별 매입 및 기타거래",
    "PurchasesAndOthersRelatedPartyTransactions": "[주석] 특수관계자 매입 및 기타거래 합계",

    # 2. 온실가스 관련
    "EmissionObligation": "[주석] 온실가스 배출부채 (기초/기말)",
    "EmissionRightsAllocatedFreeOfCharge": "[주석] 무상할당 배출권",
    "EstimatedAmountOfEmission": "[주석] 추정 온실가스 배출량",
    "IncreaseInAllocationAllowancesForGreenhouseGasEmissions": "[주석] 배출권 추가 할당량",

    # 3. 주식기준보상 (스톡옵션) 관련
    "ExpenseArisingFromEmployeeShareBasedPaymentTransactions": "[주석] 주식기준보상비용",

    # 4. 금융비용 & 리스부채 이자 관련
    "InterestExpenseForFinancialLiabilitiesMeasuredAtAmortisedCost": "[주석] 상각후원가 금융부채 이자비용",
    "InterestExpenseOnLeaseLiabilitiesCashOutflowFromOperatingActivities": "[주석] 리스부채 이자지급액(영업활동)",

    # 5. 충당부채, 공정가치 및 기타 조정 항목
    "IncreaseDecreaseThroughTransfersAndOtherChangesOtherProvisions": "기타충당부채의 기타 변동",
    "NetIncreaseDecreaseOtherProvisionsOf": "[주석] 기타충당부채 순증감",
    "OtherAdjustmentsToReconcileProfitLoss": "[현금흐름] 당기순손익 조정 기타",
    "OtherChangesFairValueMeasurementAssets": "[주석] 공정가치 측정자산 기타변동",
    "AdjustmentsForOtherAssetsAndLiabilitiesOfOperatingActivities": "[현금흐름] 영업활동 기타 자산부채 변동",

    # 6. 지급보증, 차입금, 외화 및 사채 주석 항목
    "LimitAmountOfProvisionOfGuaranteesByToEntityNonPfUsd": "[주석] 외화 지급보증 한도액(USD)",
    "BorrowingsUsdOf": "[주석] 외화 차입금 명세(USD)",
    "NotionalAmountInForeignCurrencyOf": "[주석] 외화 사채 액면금액",
    "BorrowingsRelatedPartiesOf": "[주석] 종속기업/특수관계자 차입금",
    "CurrentLoansReceivedOfDisclosureOfDetailedInformationAboutBorrowings": "[주석] 단기차입금 명세",
    "CurrentLoansReceivedOfFinancialLiabilities": "[주석] 금융부채 범주별 단기차입금",
    "CurrentPortionOfOtherNonCurrentBorrowings": "[주석] 유동성장기차입금 명세",

    # 7. 주식, 자본, 비율 및 주당손익 관련
    "PercentageOfOwnershipOf": "[주석] 보유 상장주식 지분율",
    "AcquisitionCostOfTheSharesDeliveredOf": "[주석] 교부주식 취득원가",
    "DebtToEquityRatioOfDisclosureOfDebtRatio": "[주석] 부채비율",
    "WeightedAverageNumberOfPreferredSharesUsedInCalculatingBasicEarningsPerShare": "[주석] 기본주당이익 계산용 우선주식수",
    "WeightedAverageNumberOfPreferredSharesUsedInCalculatingDilutedEarningsPerShare": "[주석] 희석주당이익 계산용 우선주식수",

    # 8. 판매비와관리비 (판관비) 상세
    "SellingGeneralAndAdministrativeExpenseExceptForResearchAndDevelopment": "[주석] 연구개발비 제외 판관비",

    # 9. 유형/무형자산 기타 변동 주석
    "IncreaseDecreaseThroughOtherChangesIntangibleAssetsAndGoodwill": "[주석] 무형자산 및 영업권 기타 변동",
    "IncreaseDecreaseThroughOtherChangesIntangibleAssetsOtherThanGoodwill": "[주석] 영업권 외 무형자산 기타 변동",
    "IncreaseDecreaseThroughOtherChangesPropertyPlantAndEquipment": "[주석] 유형자산 기타 변동",
}

def get_local_name(tag: str) -> str:
    """Strips namespace from XML tag."""
    if '}' in tag:
        return tag.split('}')[-1]
    return tag

# Korean translation dict for common camelCase word segments (used by smart_label_from_tag)
_WORD_KO = {
    'Revenue': '매출', 'Revenues': '수익', 'Sales': '매출', 'Cost': '원가',
    'Profit': '이익', 'Loss': '손실', 'Assets': '자산', 'Asset': '자산',
    'Liabilities': '부채', 'Liability': '부채', 'Equity': '자본',
    'Cash': '현금', 'Borrowings': '차입금', 'Bonds': '사채',
    'Notional': '명목', 'Amount': '금액', 'Foreign': '외화', 'Currency': '통화',
    'Related': '특수관계', 'Party': '거래처', 'Parties': '거래처',
    'Transaction': '거래', 'Transactions': '거래',
    'Others': '기타', 'Other': '기타',
    'Total': '합계', 'Interest': '이자', 'Income': '수익', 'Expense': '비용',
    'Payment': '지급', 'Receivable': '채권', 'Payable': '채무',
    'Property': '자산', 'Plant': '설비', 'Equipment': '장비',
    'Intangible': '무형자산', 'Inventory': '재고', 'Inventories': '재고자산',
    'Debt': '부채', 'Loan': '대출', 'Loans': '대출금',
    'Capital': '자본금', 'Reserve': '준비금', 'Surplus': '잉여금',
    'Dividend': '배당', 'Tax': '세금', 'Sales': '매출',
    'Purchase': '매입', 'Purchases': '매입',
    # Connectives and structural words → strip (None)
    'And': None, 'In': None, 'For': None, 'From': None,
    'Between': None, 'With': None, 'At': None, 'By': None,
    'The': None, 'A': None, 'Is': None,
    'Disclosure': None, 'Of': None, 'Detail': None, 'Detailed': None,
    'Information': None, 'About': None, 'Line': None, 'Items': None,
    'Item': None, 'Table': None, 'Member': None, 'Axis': None,
}

# Signatures that indicate a tag is an internal disclosure-table structural element
_DISCLOSURE_SUFFIXES = (
    'LineItemsOf', 'TableOfItems', 'OfDisclosureOf', 'LineItems',
    'TableTable', 'TotalLineItems', 'TotalTableTable',
)

# Pattern for auto-generated placeholder labels from authoring tools (optionally prefixed with 기말/기초/기타 등)
_GARBAGE_LABEL_RE = re.compile(r'^(기말|기초|기타)?\s*(새\s*아이템|New Item|아이템)\s*(\(\d+\))?\s*(합계|Total)?\s*$')

def _is_garbage_label(text: str) -> bool:
    """Return True if this label was auto-generated and contains no semantic value."""
    return bool(_GARBAGE_LABEL_RE.match(text.strip()))

def smart_label_from_tag(tag_name: str, en_label_map: Dict[str, str] = None) -> str:
    """
    Convert a long XBRL disclosure-table tag (e.g. NotionalAmount...TableOfItems)
    into a readable Korean label.

    Strategy:
      1. Try the English label map (lab-en.xml) first — pick the readable en label
         and look it up in TAG_MAP or translate word-by-word.
      2. Fall back to camelCase decomposition of the leading semantic token.
    """
    # 1. Try en_label_map (if passed from lab-en.xml)
    if en_label_map:
        en_label = en_label_map.get(tag_name, "")
        if en_label:
            # Quick lookup: does the English label appear verbatim in TAG_MAP values?
            for ko_key, ko_val in TAG_MAP.items():
                if ko_key.lower() in en_label.lower():
                    return ko_val

    # 2. Strip well-known structural suffixes to expose the semantic prefix.
    # Strategy: find the *earliest* occurrence of any disclosure boundary marker
    # so context words appearing just before the 1st 'OfDisclosureOf' are kept.
    semantic = tag_name
    BOUNDARY_MARKERS = [
        'OfDisclosureOfDetailedInformationAbout',
        'OfDisclosureOf',
        'LineItemsOfDisclosure',
        'TotalLineItems',
        'TotalTableTable',
        'TableOfItems',
        'TableTable',
        'LineItemsOf',
        'TotalLineItemsOf',
        'LineItems',
    ]
    earliest_pos = len(semantic)
    chosen_marker = ''
    for marker in BOUNDARY_MARKERS:
        pos = semantic.find(marker)
        if 0 < pos < earliest_pos:
            earliest_pos = pos
            chosen_marker = marker
    if earliest_pos < len(semantic):
        semantic = semantic[:earliest_pos]

    # 2b. If the boundary was 'OfDisclosureOf...About', the text immediately
    #     following 'About' is the disclosure *subject* (e.g. 'Borrowings').
    #     Extract the first camelCase segment and append it for richer context.
    about_suffix = None
    if chosen_marker and 'About' in chosen_marker:
        after_boundary = tag_name[earliest_pos + len(chosen_marker):]
        m = re.match(r'^([A-Z][a-z]+(?:[A-Z][a-z]+)*)', after_boundary)
        if m:
            about_word = m.group(1)
            # Only append if it's a known semantic word
            if _WORD_KO.get(about_word) is not None:
                about_suffix = about_word

    # 3. Decompose camelCase into words, translate non-None words, join
    words = re.sub(r'([A-Z])', r' \1', semantic).split()
    if about_suffix:
        words += re.sub(r'([A-Z])', r' \1', about_suffix).split()

    translated = []
    for w in words:
        ko = _WORD_KO.get(w)
        if ko is not None:
            translated.append(ko)
        elif ko is None and w in _WORD_KO:
            pass  # skip structural words mapped to None
        else:
            translated.append(w)  # keep original if unknown

    # Deduplicate adjacent identical tokens (e.g. '거래 거래')
    deduped = []
    for tok in translated:
        if not deduped or deduped[-1] != tok:
            deduped.append(tok)
    label = " ".join(deduped).strip()

    # 4. If still empty, return the tag as-is
    return label if label else tag_name

def _is_disclosure_table_tag(tag_name: str) -> bool:
    """Return True when a tag looks like a structural Disclosure-Table element."""
    return any(s in tag_name for s in _DISCLOSURE_SUFFIXES)


def parse_xbrl_file(file_path: str, label_map: Dict[str, str] = None, en_label_map: Dict[str, str] = None) -> Dict[str, Any]:
    """Parses an XBRL/IXD XML file and extracts contexts, facts, and structure."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
        
    local_tags_map = TAG_MAP.copy()
    if label_map:
        local_tags_map.update(label_map)
        
    tree = ET.parse(file_path)
    root = tree.getroot()
    
    # 1. Define namespaces
    ns = {
        'xbrli': 'http://www.xbrl.org/2003/instance',
        'link': 'http://www.xbrl.org/2003/linkbase',
        'xbrldi': 'http://xbrl.org/2006/xbrldi'
    }
    
    # Extract extra namespace mappings from root
    # (Handling cases where prefixes are dynamic)
    for key, value in root.attrib.items():
        if key.startswith('xmlns:'):
            ns[key.split(':')[1]] = value
            
    # Find all contexts
    # Syntax: xpath search for 'xbrli:context' or local name 'context'
    contexts = {}
    
    # Try finding context elements
    context_elems = root.findall('.//{http://www.xbrl.org/2003/instance}context')
    if not context_elems:
        context_elems = root.findall('.//context') # Fallback if namespaces aren't registered
        
    for ctx in context_elems:
        ctx_id = ctx.get('id')
        if not ctx_id:
            continue
            
        # Get period
        period_elem = ctx.find('.//{http://www.xbrl.org/2003/instance}period')
        if period_elem is None:
            period_elem = ctx.find('.//period')
            
        period_info = {}
        if period_elem is not None:
            instant = period_elem.find('.//{http://www.xbrl.org/2003/instance}instant')
            if instant is None:
                instant = period_elem.find('.//instant')
                
            if instant is not None:
                period_info['type'] = 'Instant'
                period_info['value'] = instant.text.strip()
            else:
                start_date = period_elem.find('.//{http://www.xbrl.org/2003/instance}startDate')
                end_date = period_elem.find('.//{http://www.xbrl.org/2003/instance}endDate')
                if start_date is None:
                    start_date = period_elem.find('.//startDate')
                if end_date is None:
                    end_date = period_elem.find('.//endDate')
                    
                if start_date is not None and end_date is not None:
                    period_info['type'] = 'Duration'
                    period_info['value'] = f"{start_date.text.strip()} ~ {end_date.text.strip()}"
                    period_info['startDate'] = start_date.text.strip()
                    period_info['endDate'] = end_date.text.strip()
        
        # Get dimensions (scenario or segment)
        dimensions = []
        scenario_elem = ctx.find('.//{http://www.xbrl.org/2003/instance}scenario')
        if scenario_elem is None:
            scenario_elem = ctx.find('.//scenario')
            
        if scenario_elem is not None:
            explicit_members = scenario_elem.findall('.//{http://xbrl.org/2006/xbrldi}explicitMember')
            if not explicit_members:
                explicit_members = scenario_elem.findall('.//explicitMember') # Namespace wildcard
                
            for mem in explicit_members:
                dim_attr = mem.get('dimension')
                dim_clean = get_local_name(dim_attr) if dim_attr else "Dimension"
                member_val = mem.text.strip() if mem.text else ""
                member_clean = get_local_name(member_val)
                dimensions.append({
                    'dimension': dim_clean,
                    'member': member_clean,
                    'member_ko': MEMBER_MAP.get(member_clean, member_clean)
                })
                
        contexts[ctx_id] = {
            'period': period_info,
            'dimensions': dimensions
        }
        
    # 2. Extract facts (items with contextRef and unitRef, representing financial values)
    facts = []
    # Loop through all elements in the XML
    for child in root.iter():
        context_ref = child.get('contextRef')
        unit_ref = child.get('unitRef')
        
        # If it has contextRef, it's an XBRL fact
        if context_ref:
            tag_name = get_local_name(child.tag)
            text_val = child.text.strip() if child.text else ""
            
            # Skip empty nodes, schemas, etc.
            if not text_val or tag_name in ['schemaRef', 'measure']:
                continue
                
            # Attempt to convert to number
            try:
                # Remove spaces
                val_clean = re.sub(r'\s+', '', text_val)
                # Parse scientific notation or standard float
                num_val = float(val_clean)
                # Keep as int if appropriate
                if num_val.is_integer():
                    num_val = int(num_val)
            except ValueError:
                num_val = text_val # Keep as text if failed (e.g. notes)
                
            decimals = child.get('decimals')
            
            ctx_details = contexts.get(context_ref, {'period': {'type': 'Unknown', 'value': 'Unknown'}, 'dimensions': []})
            
            # Helper to create dimension label
            dims = ctx_details['dimensions']
            dim_label = ""
            if dims:
                # e.g., "연결, 사업부문 A" or "별도"
                dim_label = ", ".join([d['member_ko'] for d in dims])
            else:
                dim_label = "기본" # General/Default
                
            # Get name_ko with primary (local_tags_map) -> secondary (CUSTOM_LABEL_DICT) lookup
            name_ko = local_tags_map.get(tag_name)
            
            # DART XML 레이블보다 우선하는 강제 오버라이드 룰 적용
            if tag_name in FORCE_OVERRIDE_MAP:
                name_ko = FORCE_OVERRIDE_MAP[tag_name]
            else:
                for k, v in FORCE_OVERRIDE_MAP.items():
                    if k.endswith('...') and tag_name.startswith(k[:-3]):
                        name_ko = v
                        break
            
            # Generic/ugly presentation terms to override for standard concepts
            UGLY_GENERIC_NAMES = ['기말', '기초', '조정', '사용', '처분', '취득', '합계', '기타', '매입 등', '매입등', '매입 등, 특수관계자거래']
            # If name_ko is a generic word and we have a better mapping in either dictionary OR prefix rules, mark as ugly
            has_better_rule = (tag_name in CUSTOM_LABEL_DICT) or any(tag_name.startswith(p) for p in CUSTOM_LABEL_PREFIX_RULES)
            is_ugly = name_ko in UGLY_GENERIC_NAMES and has_better_rule
            
            # Also treat auto-generated garbage labels ('새 아이템 (N) 합계') as missing
            if name_ko and _is_garbage_label(name_ko):
                name_ko = None

            if not name_ko or name_ko == tag_name or is_ugly:
                name_ko = CUSTOM_LABEL_DICT.get(tag_name)

            # 접두사 기반 주석(Note) 매칭 룰 우선 적용
            if not name_ko or name_ko == tag_name:
                for prefix, fallback_lbl in CUSTOM_LABEL_PREFIX_RULES.items():
                    if tag_name.startswith(prefix):
                        name_ko = fallback_lbl
                        break

            # For long Disclosure-Table structural tags with no good Korean label,
            # derive a readable label via camelCase analysis
            if (not name_ko or name_ko == tag_name) and _is_disclosure_table_tag(tag_name):
                name_ko = smart_label_from_tag(tag_name, en_label_map=en_label_map)

            # Final fallback: use tag name itself
            if not name_ko:
                name_ko = tag_name
                
            facts.append({
                'tag': tag_name,
                'name_ko': name_ko,
                'value': num_val,
                'unit': unit_ref,
                'decimals': decimals,
                'context_ref': context_ref,
                'period_type': ctx_details['period'].get('type'),
                'period': ctx_details['period'].get('value'),
                'dimension_label': dim_label,
                'dimensions': dims
            })
            
    # Synthesize Total Equity if missing and parent/noncontrolling interests exist
    facts_by_context = {}
    for f in facts:
        c_ref = f['context_ref']
        if c_ref not in facts_by_context:
            facts_by_context[c_ref] = {}
        facts_by_context[c_ref][f['tag']] = f

    synthetic_equity_facts = []
    for c_ref, context_facts in facts_by_context.items():
        if 'Equity' not in context_facts or context_facts['Equity']['value'] == 0:
            if 'EquityAttributableToOwnersOfParent' in context_facts:
                parent_eq_fact = context_facts['EquityAttributableToOwnersOfParent']
                parent_eq_val = parent_eq_fact['value'] or 0
                non_ctrl_eq_val = 0
                if 'NoncontrollingInterests' in context_facts:
                    non_ctrl_eq_val = context_facts['NoncontrollingInterests']['value'] or 0
                other_cap_val = 0
                if 'OtherCapitalComponents' in context_facts:
                    other_cap_val = context_facts['OtherCapitalComponents']['value'] or 0
                
                if isinstance(parent_eq_val, (int, float)) and parent_eq_val != 0:
                    val = parent_eq_val + non_ctrl_eq_val + other_cap_val
                    synthetic_equity_facts.append({
                        'tag': 'Equity',
                        'name_ko': '자본총계',
                        'value': val,
                        'unit': parent_eq_fact['unit'],
                        'decimals': parent_eq_fact['decimals'],
                        'context_ref': c_ref,
                        'period_type': parent_eq_fact['period_type'],
                        'period': parent_eq_fact['period'],
                        'dimension_label': parent_eq_fact['dimension_label'],
                        'dimensions': parent_eq_fact['dimensions']
                    })

    if synthetic_equity_facts:
        synthetic_context_refs = {sf['context_ref'] for sf in synthetic_equity_facts}
        facts = [f for f in facts if not (f['tag'] == 'Equity' and f['context_ref'] in synthetic_context_refs)]
        facts.extend(synthetic_equity_facts)

    # Calculate DataFrame
    df = pd.DataFrame(facts)
    
    return {
        'contexts': contexts,
        'facts': facts,
        'dataframe': df
    }

def construct_2d_pivot(facts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Pivots flat facts list into a multidimensional 2D financial statement table.
    
    핵심 수정: 동일한 태그+기간 조합에서
    - dimension_label == '기본' (Axis/Member 없는 본문 재무제표 컨텍스트) 값을 최우선 사용
    - 주석용 세부 컨텍스트(Axis/Member 포함)는 본문 데이터가 없을 때만 폴백으로 사용
    
    이를 통해 Assets(자산총계)가 주석 속 사업부문·담보·해외법인 세부 자산 값으로
    덮어씌워지는 버그를 근본적으로 해결합니다.
    """
    if not facts:
        return {'columns': [], 'rows': []}
        
    df = pd.DataFrame(facts)
    
    # 수치 팩트만 대상
    df_num = df[df['value'].apply(lambda x: isinstance(x, (int, float)))].copy()
    
    if df_num.empty:
        return {'columns': [], 'rows': []}

    # ─────────────────────────────────────────────────────────────
    # [핵심] 본문(base) 팩트와 주석/세부(note) 팩트 분리
    # dimension_label == '기본' → Axis/Member 없는 본문 재무제표 Context
    # 그 외 → 주석 세부 Context (사업부문, 지역별, 담보 등)
    # ─────────────────────────────────────────────────────────────
    df_base = df_num[df_num['dimension_label'] == '기본'].copy()
    df_note = df_num[df_num['dimension_label'] != '기본'].copy()

    def make_col_header(row):
        per = row['period']
        dim = row['dimension_label']
        if dim == '기본':
            return per  # 본문: 기간만 표시 (e.g. "2026-03-31")
        return f"{per} ({dim})"  # 주석세부: 기간+멤버 표시

    df_base.loc[:, 'col_header'] = df_base.apply(make_col_header, axis=1)
    df_note.loc[:, 'col_header'] = df_note.apply(make_col_header, axis=1)

    # 본문 피벗: 동일 tag+col_header에 여러 값이 오면 max(절대값 기준 가장 큰 값 = 총계)를 사용
    def pick_largest_abs(series):
        """같은 태그·기간에 여러 본문 값이 있으면 절대값 기준 최대값(= 통합 총계)을 선택"""
        if len(series) == 1:
            return series.iloc[0]
        return series.iloc[series.abs().argmax()]

    pivot_base = df_base.pivot_table(
        index=['tag', 'name_ko'],
        columns='col_header',
        values='value',
        aggfunc=pick_largest_abs
    )

    # 주석 세부 피벗: 본문에 없는 tag+col_header 조합에만 보충
    if not df_note.empty:
        pivot_note = df_note.pivot_table(
            index=['tag', 'name_ko'],
            columns='col_header',
            values='value',
            aggfunc='first'
        )
        # outer join 후 본문 값을 우선(combine_first: 본문이 NaN인 셀만 주석으로 채움)
        pivot_df = pivot_base.combine_first(pivot_note)
    else:
        pivot_df = pivot_base

    # 열 순서: 본문 기간 열 먼저, 주석 세부 열 뒤에
    base_cols = sorted([c for c in pivot_df.columns if '(' not in c])
    note_cols = sorted([c for c in pivot_df.columns if '(' in c])
    pivot_df = pivot_df[base_cols + note_cols]

    # Reset index to export
    pivot_df = pivot_df.reset_index()
    
    # 재무제표 표준 항목 정렬 순서
    prio_map = {
        'CurrentAssets': 1,
        'NonCurrentAssets': 2,
        'Assets': 3,
        'CurrentLiabilities': 4,
        'NonCurrentLiabilities': 5,
        'Liabilities': 6,
        'Equity': 7,
        'EquityAndLiabilities': 8,
        'Revenue': 9,
        'CostOfSales': 10,
        'GrossProfit': 11,
        'ResearchAndDevelopmentExpense': 12,
        'SellingGeneralAndAdministrativeExpense': 13,
        'ProfitLossFromOperatingActivities': 14,
        'IncomeTaxExpense': 15,
        'ProfitLoss': 16
    }
    
    pivot_df['prio'] = pivot_df['tag'].map(lambda x: prio_map.get(x, 99))
    pivot_df = pivot_df.sort_values(by='prio').drop(columns=['prio'])
    
    columns = list(pivot_df.columns)
    columns.remove('tag')
    columns.remove('name_ko')
    
    result_columns = ['계정과목(영어)', '계정과목(한글)'] + columns
    
    rows = []
    for _, r in pivot_df.iterrows():
        row_dict = {
            'tag': r['tag'],
            'name_ko': r['name_ko']
        }
        for col in columns:
            val = r[col]
            row_dict[col] = float(val) if pd.notna(val) else None
        rows.append(row_dict)

    # -------------------------------------------------------------
    # [추가] 피벗 테이블 내 Equity(자본총계) 수치 정합성 보완
    # -------------------------------------------------------------
    # 만약 자본총계 행이 아예 존재하지 않는 경우 새로이 추가해줍니다.
    has_equity_row = any(r['tag'] == 'Equity' for r in rows)
    if not has_equity_row and any(r['tag'] in ('Assets', 'Liabilities') for r in rows):
        equity_row = {
            'tag': 'Equity',
            'name_ko': '자본총계'
        }
        for col in columns:
            equity_row[col] = None
        rows.append(equity_row)

    # 각 열(기간/컨텍스트)별로 Assets, Liabilities, Equity 관계 검증 및 보완
    for col in columns:
        assets_val = next((r[col] for r in rows if r['tag'] == 'Assets' and r[col] is not None), None)
        liab_val = next((r[col] for r in rows if r['tag'] == 'Liabilities' and r[col] is not None), None)
        
        if assets_val is not None and liab_val is not None:
            expected_equity = assets_val - liab_val
            
            # Equity 행을 찾아서 보완
            for r in rows:
                if r['tag'] == 'Equity':
                    # 기존 자본 수치가 없거나 대차가 안 맞으면 보완 수치로 덮어씌움
                    if r[col] is None or r[col] != expected_equity:
                        r[col] = expected_equity
        
    return {
        'columns': result_columns,
        'rows': rows
    }


def parse_label_linkbase(xml_content: bytes) -> Dict[str, str]:
    """Parses an XBRL label linkbase xml file and extracts element-to-Korean label mappings."""
    label_map = {}
    try:
        root = ET.fromstring(xml_content)
        # Find all label elements first
        # Format: <link:label xml:lang="ko" ...>Label Text</link:label>
        labels = {}
        for elem in root.iter():
            local_name = elem.tag.split('}')[-1]
            if local_name == 'label':
                lang = elem.get('{http://www.w3.org/XML/1998/namespace}lang') or elem.get('lang')
                role = elem.get('{http://www.w3.org/1999/xlink}role') or elem.get('role')
                if lang == 'ko':
                    label_id = elem.get('{http://www.w3.org/1999/xlink}label') or elem.get('label')
                    text = elem.text.strip() if elem.text else ""
                    if label_id and text:
                        # Standard label role preferred
                        if label_id not in labels or 'role/label' in str(role):
                            # Skip auto-generated garbage labels from authoring tools
                            if not _is_garbage_label(text):
                                labels[label_id] = text

        # Find all label arcs
        # Format: <link:labelArc xlink:from="..." xlink:to="..."/>
        arcs = []
        for elem in root.iter():
            local_name = elem.tag.split('}')[-1]
            if local_name == 'labelArc':
                frm = elem.get('{http://www.w3.org/1999/xlink}from') or elem.get('from')
                to = elem.get('{http://www.w3.org/1999/xlink}to') or elem.get('to')
                if frm and to:
                    arcs.append((frm, to))

        # Find all locators
        # Format: <link:loc xlink:href="...#TagName" xlink:label="loc_TagName"/>
        locators = {}
        for elem in root.iter():
            local_name = elem.tag.split('}')[-1]
            if local_name == 'loc':
                href = elem.get('{http://www.w3.org/1999/xlink}href') or elem.get('href')
                label_id = elem.get('{http://www.w3.org/1999/xlink}label') or elem.get('label')
                if href and label_id:
                    # Keep both the full tag name and a prefix-stripped fallback version
                    tag_name = href.split('#')[-1]
                    locators[label_id] = tag_name
                    if '_' in tag_name:
                        # e.g., "ifrs-full_Revenue" -> "Revenue" (stripped standard prefix)
                        locators[label_id + "_stripped"] = tag_name.split('_', 1)[-1]

        # Resolve mappings (concept -> arc -> label)
        for frm, to in arcs:
            tag = locators.get(frm)
            lbl_text = labels.get(to)
            
            # 1. Map the full concept tag if defined
            if tag and lbl_text:
                label_map[tag] = lbl_text
                
            # 2. Map the stripped version if available (e.g. for standard schema matching)
            stripped_key = frm + "_stripped"
            if stripped_key in locators and lbl_text:
                label_map[locators[stripped_key]] = lbl_text
                
            # Backup: if locator not registered, parse from labelId directly
            if not tag and lbl_text:
                tag_candidate = frm.replace('loc_', '')
                label_map[tag_candidate] = lbl_text
                if '_' in tag_candidate:
                    label_map[tag_candidate.split('_', 1)[-1]] = lbl_text
    except Exception as e:
        print(f"Error parsing label linkbase: {e}")
    return label_map
