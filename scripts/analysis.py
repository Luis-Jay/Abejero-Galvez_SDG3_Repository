import pandas as pd, numpy as np
import sys
df=pd.read_csv(sys.argv[1] if len(sys.argv)>1 else 'data/raw/WDI_Health_Wide_1976_2024.csv')
C=['Philippines','Indonesia','Thailand','Malaysia']
ind=list(df.columns[2:])
def v(c,col,y):
    s=df[(df.Country==c)&(df.Year==y)][col]; return float(s.iloc[0]) if len(s) and pd.notna(s.iloc[0]) else None
def arr(c,col,y0,y1):
    a,b=v(c,col,y0),v(c,col,y1); return round((1-(b/a)**(1/(y1-y0)))*100,2)
print('--- ARR under-5 (annual rate of reduction %)')
for c in C: print(c,[ (p,arr(c,'Under5_Mortality_per1000',*p)) for p in [(1976,2000),(2000,2014),(2014,2024),(1976,2024)]])
print('--- ARR MMR')
for c in C: print(c,[(p,arr(c,'Maternal_Mortality_per100k',*p)) for p in [(1985,2000),(2000,2015),(2015,2023)]])
print('--- TB change')
for c in C: print(c, v(c,'TB_Incidence_per100k',2000), v(c,'TB_Incidence_per100k',2019), v(c,'TB_Incidence_per100k',2024), 'min', df[df.Country==c].TB_Incidence_per100k.min(), df[df.Country==c].loc[df[df.Country==c].TB_Incidence_per100k.idxmin(),'Year'])
# PH years to target
ph=lambda col,y: v('Philippines',col,y)
r=arr('Philippines','Under5_Mortality_per1000',2014,2024)/100
u=ph('Under5_Mortality_per1000',2024); print('PH U5 2030 proj', round(u*(1-r)**6,1), 'years to 25', round(np.log(25/u)/np.log(1-r),1))
r2=arr('Philippines','Maternal_Mortality_per100k',2015,2023)/100
m=ph('Maternal_Mortality_per100k',2023); print('PH MMR 2030 proj', round(m*(1-r2)**7,1))
print('--- pre/post UHC (avg annual change)')
for col in ['Under5_Mortality_per1000','Infant_Mortality_per1000','TB_Incidence_per100k','Life_Expectancy_Years','Measles_Immunization_Pct','Health_Expenditure_PctGDP','Maternal_Mortality_per100k']:
    for c in ['Philippines']:
        y1=2024 if v(c,col,2024) is not None else 2023
        pre=(v(c,col,2019)-v(c,col,2014))/5; post=(v(c,col,y1)-v(c,col,2019))/(y1-2019)
        print(col, round(v(c,col,2014),2), round(v(c,col,2019),2), round(v(c,col,y1),2), y1, 'pre/yr',round(pre,2),'post/yr',round(post,2))
print('--- complete window 2000-2023')
w=df[(df.Year>=2000)&(df.Year<=2023)]
print('rows',len(w),'missing',int(w[ind].isna().sum().sum()))
print(w[ind].corr().round(2).to_string())
print('pooled r HE-U5',round(w.Health_Expenditure_PctGDP.corr(w.Under5_Mortality_per1000),3))
for c in C:
    d=w[w.Country==c]; print(c,'r',round(d.Health_Expenditure_PctGDP.corr(d.Under5_Mortality_per1000),2),'avgHE',round(d.Health_Expenditure_PctGDP.mean(),2))
# partial: control for year (detrend)
from numpy.linalg import lstsq
res=[]
for c in C:
    d=w[w.Country==c]
    for col in ['Health_Expenditure_PctGDP','Under5_Mortality_per1000']:
        X=np.c_[np.ones(len(d)),d.Year]; b=lstsq(X,d[col],rcond=None)[0]; d=d.assign(**{col+'_r':d[col]-X@b})
    res.append(d)
R=pd.concat(res); print('detrended within-country r', round(R.Health_Expenditure_PctGDP_r.corr(R.Under5_Mortality_per1000_r),2))
print('--- LE'); [print(c, v(c,'Life_Expectancy_Years',1976), v(c,'Life_Expectancy_Years',2024)) for c in C]
print('--- measles min 2021'); [print(c, v(c,'Measles_Immunization_Pct',2019), v(c,'Measles_Immunization_Pct',2021), v(c,'Measles_Immunization_Pct',2024)) for c in C]
print('--- rank U5 by year PH'); 
for y in [1976,1990,2000,2010,2014,2024]:
    s=df[df.Year==y].set_index('Country').Under5_Mortality_per1000.sort_values(); print(y, list(s.index).index('Philippines')+1, s.round(1).to_dict())
print('--- outliers IQR per indicator (full)')
for col in ind:
    s=df[col].dropna(); q1,q3=s.quantile([.25,.75]); iqr=q3-q1; o=df[(df[col]>q3+1.5*iqr)|(df[col]<q1-1.5*iqr)]
    print(col, len(o), o[['Country','Year']].head(6).values.tolist())
print('--- skew'); print(df[ind].skew().round(2))
