# EJEMPLO: generador de una vista Fact (4VF) + modelo analítico (5AM) a partir del CSN de una vista origen.
# Genera ejemplo_vista_fact.json y ejemplo_modelo_analitico.json (validados con create y cuadre al céntimo).
# Úsalo como patrón: lee el CSN origen exportado con 'read', copia tipos/etiquetas y genera vista Fact + modelo analítico.
# Adaptar SRC, VIEW, AM, etiquetas, columnas, filtros y medidas a cada desarrollo; nombres según la norma de nomenclatura v2 (referencias/nomenclatura.md).
# El origen 3VF_CO_COSTES_REAL_PLAN es una vista Fact de costes real/plan por centro de coste (exporta la tuya con read a ref\ORIGEN.json).
import json, copy
src = json.load(open('ref/ORIGEN.json'))
sel = src['definitions']['3VF_CO_COSTES_REAL_PLAN']['elements']
SRC = '3VF_CO_COSTES_REAL_PLAN'
VIEW = '4VF_FI_REAL_VS_PLAN'
AM = '5AM_FI_REAL_VS_PLAN'
VIEW_LABEL = 'Real frente a plan hechos ledger 0L'
AM_LABEL = 'Real frente a plan'

def el(name):
    e = copy.deepcopy(sel[name]); e.pop('notNull', None); return e

passthrough = ['SourceLedger','Ledger','CompanyCode','FiscalYear','AccountingDocument',
 'FinancialPlanningReqTransSqnc','FinancialPlanningDataPacket','ActualPlanJournalEntryItem',
 'FiscalPeriod','FiscalYearPeriod','FiscalYearVariant','PostingDate','DocumentDate',
 'ChartOfAccounts','GLAccount','ControllingArea','CostCenter','CostCenterCategory','ProfitCenter',
 'Customer','Supplier','BusinessTransactionType',
 'CompanyCodeCurrency','GlobalCurrency','TransactionCurrency']
renamed = [('/SAP/1_PLANNINGCATEGORY','PlanningCategory','Planning category'),
           ('/SAP/1_SEGMENT','Segment','Segment'),
           ('/SAP/1_FUNCTIONALAREA','FunctionalArea','Functional area'),
           ('/SAP/1_ORDERID','OrderID','Order')]
amt = sel['AmountInCompanyCodeCurrency']
dec = {'type':'cds.Decimal','precision':amt.get('precision',13),'scale':amt.get('scale',2)}

elements, cols = {}, []
for c in passthrough:
    elements[c] = el(c); cols.append({'ref':[c]} | ({'key':True} if sel[c].get('key') else {}))
for s,t,l in renamed:
    e = el(s); e['@EndUserText.label'] = l; elements[t] = e; cols.append({'ref':[s],'as':t})

elements['TipoDato'] = {'@EndUserText.label':'Tipo de dato (REAL/PLAN)','type':'cds.String','length':4}
cols.append({'xpr':['case','when',{'ref':['SourceLedger']},'=',{'val':''},'then',{'val':'PLAN'},'else',{'val':'REAL'},'end'],'as':'TipoDato'})

def m(name,label,expr_case):
    elements[name] = {'@EndUserText.label':label, **dec,
                      '@Analytics.measure':True, '@Aggregation.default':{'#':'SUM'}}
    cols.append({'xpr':expr_case,'as':name})
def case(cond_val, col, sign=1):
    then = {'ref':[col]} if sign==1 else {'xpr':[{'val':0},'-',{'ref':[col]}]}
    return ['case','when',{'ref':['SourceLedger']},cond_val[0],{'val':''},'then',then,'else',{'val':0},'end']

for cur,col,suf in [('sociedad','AmountInCompanyCodeCurrency','CC'),('global','AmountInGlobalCurrency','GC')]:
    m(f'ImporteReal{suf}', f'Real ({cur})',  case(['<>'],col))
    m(f'ImportePlan{suf}', f'Plan ({cur})',  case(['='],col))
    m(f'Desviacion{suf}', f'Desviación Real-Plan ({cur})',
      ['case','when',{'ref':['SourceLedger']},'=',{'val':''},'then',{'xpr':[{'val':0},'-',{'ref':[col]}]},'else',{'ref':[col]},'end'])

sql_cols = [f'"{c}"' for c in passthrough] + [f'"{s}" AS "{t}"' for s,t,_ in renamed] + [
 "CASE WHEN \"SourceLedger\" = '' THEN 'PLAN' ELSE 'REAL' END AS \"TipoDato\""]
for col,suf in [('AmountInCompanyCodeCurrency','CC'),('AmountInGlobalCurrency','GC')]:
    sql_cols += [f"CASE WHEN \"SourceLedger\" <> '' THEN \"{col}\" ELSE 0 END AS \"ImporteReal{suf}\"",
                 f"CASE WHEN \"SourceLedger\" = '' THEN \"{col}\" ELSE 0 END AS \"ImportePlan{suf}\"",
                 f"CASE WHEN \"SourceLedger\" = '' THEN 0 - \"{col}\" ELSE \"{col}\" END AS \"Desviacion{suf}\""]
sql = 'SELECT\n    ' + ',\n    '.join(sql_cols) + f'\nFROM "{SRC}"\nWHERE "Ledger" = \'0L\''

view = {'definitions':{VIEW:{
  'kind':'entity',
  '@EndUserText.label':VIEW_LABEL,
  '@ObjectModel.modelingPattern':{'#':'ANALYTICAL_FACT'},
  '@ObjectModel.supportedCapabilities':[{'#':'ANALYTICAL_FACT'}],
  '@DataWarehouse.consumption.external':True,
  '@DataWarehouse.sqlEditor.query': sql,
  'elements':elements,
  'query':{'SELECT':{'from':{'ref':[SRC]},'columns':cols,
           'where':[{'ref':['Ledger']},'=',{'val':'0L'}]}}}}}
json.dump(view, open(f'{VIEW}.json','w',encoding='utf-8'), indent=2, ensure_ascii=False)
open(f'{VIEW}.sql','w',encoding='utf-8').write(sql+'\n')

# ---------- Analytic model (formato copiado de AM_CUSTOMER) ----------
measures = [k for k,v in elements.items() if v.get('@Analytics.measure')]
attrs = [k for k in elements if k not in measures]
am_el, am_cols, bl_attr, bl_meas = {}, [], {}, {}
for a in attrs:
    lab = elements[a].get('@EndUserText.label', a)
    am_el[a] = {'@EndUserText.label':lab}
    am_cols.append({'ref':[VIEW,a],'as':a})
    bl_attr[a] = {'attributeType':'AnalyticModelAttributeType.FactSourceAttribute',
                  'attributeMapping':{VIEW:{'key':a}},'text':lab,'duplicated':False}
for mm in measures:
    lab = elements[mm]['@EndUserText.label']
    am_el[mm] = {'@EndUserText.label':lab,'@AnalyticsDetails.measureType':{'#':'BASE'}}
    am_cols.append({'ref':[VIEW,mm],'as':mm})
    bl_meas[mm] = {'measureType':'AnalyticModelMeasureType.FactSourceMeasure',
                   'measureMapping':{VIEW:{'key':mm}},'text':lab,'isAuxiliary':False}
amj = {'definitions':{AM:{
   'kind':'entity','@EndUserText.label':AM_LABEL,
   '@ObjectModel.modelingPattern':{'#':'ANALYTICAL_CUBE'},
   '@ObjectModel.supportedCapabilities':[{'#':'ANALYTICAL_PROVIDER'},{'#':'_DWC_AM_EDITABLE_DIMENSION_NAMES'}],
   '@DataWarehouse.editorType':{'#':'DWCQueryModelEditor'},
   '@DataWarehouse.hanaCatalog.viewType':{'#':'CALCULATION_VIEW'},
   'elements':am_el,
   'query':{'SELECT':{'from':{'ref':[VIEW],'as':VIEW},'columns':am_cols,'mixin':{}}}}},
 'businessLayerDefinitions':{AM:{
   'identifier':{'key':AM},'text':AM_LABEL,
   'sourceModel':{'factSources':{VIEW:{'text':VIEW,'dataEntity':{'key':VIEW}}},'dimensionSources':{}},
   'exposedAssociations':{},'attributes':bl_attr,'measures':bl_meas,'crossCalculations':{},
   'version':'1.7.4','supportedCapabilities':{},'variables':{}}}}
json.dump(amj, open(f'{AM}.json','w',encoding='utf-8'), indent=2, ensure_ascii=False)
print('measures', measures); print('attrs', len(attrs))
