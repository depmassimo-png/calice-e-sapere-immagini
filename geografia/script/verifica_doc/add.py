import json,sys
R=json.load(open('risultati.json'))
def add(n,fonte,com,parte="",nota=""):
    R[n]={"fonte":fonte,"comuni":[c.strip() for c in com.split(",") if c.strip()],"parte":[c.strip() for c in parte.split(",") if c.strip()],"nota":nota}
    json.dump(R,open('risultati.json','w'),ensure_ascii=False,indent=1)
