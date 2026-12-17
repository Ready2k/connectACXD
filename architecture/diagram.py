"""Pages 8 and 9. AWS Architecture Icons, 31 July 2026 package, https://aws.amazon.com/architecture/icons/"""
from pathlib import Path
import base64
def diagram(acxd):
    parts=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1314 612" width="1314" height="612" style="display:block;margin-top:12px" role="img" aria-label="Family app, separate document, facial and speech evidence, bank decision and Connect review.">
    <defs><marker id="tipX" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#425a73"/></marker></defs>''']
    add=parts.append
    dark='#122943'
    def rect(x,y,w,h,fill,stroke='none',r=10):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.6" rx="{r}"/>')
    def text(x,y,s,size=17,col=dark,bold=500,align='middle'):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}" font-weight="{bold}" text-anchor="{align}">{s}</text>')
    def icon(n,x,y,r=52):
        data=base64.b64encode((Path(__file__).parent/'icons'/(n+'.svg')).read_bytes()).decode()
        add(f'<image x="{x-r/2}" y="{y-r/2}" width="{r}" height="{r}" href="data:image/svg+xml;base64,{data}"/>')
    def link(path,both=False,dotted=False):
        start='marker-start="url(#tipX)"' if both else ''
        dash='stroke-dasharray="6 5"' if dotted else ''
        add(f'<path d="{path}" fill="none" stroke="#425a73" stroke-width="2.3" marker-end="url(#tipX)" {start} {dash}/>')
    def left(x,y,s,size=17,b=500,col=dark):
        text(x,y,s,size,col,b,'start')
    green='#006758'; purple='#51409a'
    accent=green if acxd else purple
    def lines(x,y,ls,sz=17,step=24,col=dark):
        for k,v in enumerate(ls):left(x,y+k*step,v,sz,500,col)
    def tile(x,y,w,h,name,desc,aws=None,colour='white',stroke='#bbccda'):
        rect(x,y,w,h,colour,stroke)
        if aws:icon(aws,x+38,y+h/2,48)
        pos=x+(76 if aws else 16)
        left(pos,y+28,name,19,700)
        lines(pos,y+53,desc,16,21)
    rect(0,2,1312,334,'#e4f6f0' if acxd else '#eeeaff',accent,12)
    if acxd:
        left(18,30,'01    /    CONNECT CONTACT',16,700,green)
        text(1290,30,'“Will this certificate do?”     •     Voice and chat are separate contact paths.',17,green,600,'end')
        tile(16,47,311,93,'Family app + Touchpoint',['Link the app to a Connect contact.','Show a sample image card.'])
        link('M328 91H447',True)
        text(388,80,'Voice / chat',16)
        tile(450,47,377,93,'Connect Customer flow',['Agentic CX block → ACXD','Speech engine · agentic voice'],'Amazon-Connect')
        link('M828 91H955',True)
        text(890,80,'Invoke / exit',16)
        tile(958,47,336,93,'ACXD conversation',['Knowledge base answers the question.','Capture the latest spoken response.'])
        link('M1126 141V171')
        rect(16,174,311,101,'white','#bbccda')
        left(32,201,'App action handler',19,700)
        lines(32,227,['Check the step and contact ID.','Show help. Parent starts capture.'],16)
        rect(958,174,336,101,'white','#bbccda')
        left(975,201,'Live Sync agent node',19,700)
        lines(975,227,['Use manual context. Only pass the','current step and allowed actions.'],16)
        link('M956 194H330')
        text(640,183,'Live Sync   ·   show sample card and request scan help',16,green,600)
        link('M330 237H956')
        text(640,262,'Context API   ·   step and retry code only',16,green,600)
        left(20,312,'Quality review',17,700,green)
        left(175,312,'ACXD tags and flow traffic show retries. Contact Lens reviews eligible conversations. Neither decides identity.',17)
    else:
        left(18,30,'01    /    BANK-OWNED CHAT',16,700,purple)
        text(1290,30,'“Will this certificate do?”     •     The application tracks the current step independently of the answer.',17,purple,600,'end')
        tile(16,57,248,94,'Family web app',['Send a policy question.','Keep images out of chat.'])
        tile(315,57,253,94,'API Gateway',['POST /guide','Validate token scope.'],'Amazon-API-Gateway')
        link('M265 104H312')
        link('M569 104H613')
        tile(616,57,300,94,'AWS Lambda',['Authorise the caller.','Control the dialogue.'],'AWS-Lambda')
        tile(976,44,320,95,'Amazon Bedrock',['RetrieveAndGenerate','Answer + source citations.'],'Amazon-Bedrock')
        link('M918 92H973',True)
        tile(976,174,320,95,'Amazon DynamoDB',['Read the allowed step for','this user and application.'],'Amazon-DynamoDB')
        link('M864 153V218H973',True)
        tile(16,184,370,90,'Bank UI controller',['Render guidance. Offer the scan button','only when the application allows it.'])
        link('M692 152V226H389')
        text(539,211,'Via API Gateway',16,purple,700)
        text(539,251,'Answer + allowed step',16,purple,600)
        left(20,312,'If retrieval fails',17,700,purple)
        left(174,312,'Show the bank’s fixed checklist. Model output cannot authorise actions or change the application state.',17)
    rect(0,350,1312,57,dark)
    left(16,385,'02    /    PRIVATE BANK API',16,700,'white')
    icon('Amazon-Cognito',273,378,36)
    left(301,385,'Cognito sign-in',17,600,'white')
    left(435,385,'→   app sends JWT   →',16,500,'#ccdeef')
    icon('Amazon-API-Gateway',647,378,36)
    left(677,385,'API Gateway',17,600,'white')
    left(804,385,'→',18,500,'white')
    icon('AWS-Lambda',858,378,36)
    left(890,385,'Lambda binds each attempt to the parent',17,600,'white')
    for x,svc,title,desc in [
        (0,'Textract','Document  /  Textract',['Read fields. A separate simulated issuer','check finds a date mismatch.']),
        (441,'Rekognition','Adult face  /  Rekognition',['Fetch a fresh Face Liveness result.','Inconclusive in this simulation.']),
        ((882,'Connect','Voice  /  ACXD data request',['Send {System.utterance} to the bank.','A match cannot prove identity.']) if acxd else (882,'Transcribe','Voice  /  Transcribe',['App sends speech for transcription.','A phrase match cannot prove identity.']))]:
        link(f'M{x+214} 408V424')
        tile(x+1,426,428,85,title,desc,'Amazon-'+svc)
        add(f'<path d="M{x+214} 511V521" stroke="#425a73" stroke-width="2.3"/>')
    link('M1096 521H214V534')
    rect(1,533,1310,74,'#fff1de','#ddb07a')
    icon('AWS-Lambda',35,570,42)
    left(70,561,'Bank rule  /  Hold',18,700)
    left(70,586,'Correct words cannot override the mismatch.',16)
    link('M439 570H478')
    icon('Amazon-DynamoDB',508,570,42)
    left(543,561,'DynamoDB',18,700)
    left(543,586,'Pending · no account opened',16)
    link('M781 570H907',False,True)
    text(843,558,'Streams',15)
    icon('AWS-Lambda',937,570,42)
    link('M964 570H1000')
    icon('Amazon-Connect',1028,570,42)
    left(1061,561,'Connect task',18,700)
    left(1061,586,'Specialist review',16)
    return (''.join(parts)+'</svg>').replace('tipX','tipA' if acxd else 'tipB')
