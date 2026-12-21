import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
import assert from 'node:assert/strict'
import test from 'node:test'

const script=readFileSync('infra/junior/mobile/index.html','utf8').split('<script>')[1].split('</script>')[0]
function setup(){
 const events={}, timers=new Map(), button={}, status={}, level={}
 let resolve,reject,stops=0,closed=0
 const stream={getTracks:()=>[{stop(){stops++}}],getAudioTracks:()=>[{}]}
 const root={querySelector:()=>({focus(){}}),insertAdjacentHTML(){},append(){}}
 const context={
  window:{isSecureContext:true,scrollTo(){},addEventListener(n,f){events[n]=f}},
  document:{querySelector:n=>n==='#screen'?root:null,createElement:()=>({setAttribute(){}}),addEventListener(n,f){events[n]=f}},
  navigator:{mediaDevices:{getUserMedia(opts){
   assert.equal(opts.audio,true)
   assert.equal(opts.video,false)
   return new Promise((yes,no)=>{resolve=yes;reject=no})
  }}},
  AudioContext:class{
   async resume(){}
   async close(){closed++}
   createMediaStreamSource(){return {connect(){}}}
   createAnalyser(){return {fftSize:64,getByteTimeDomainData(a){a.fill(140)}}}
  },
  requestAnimationFrame(){},cancelAnimationFrame(){},
  setTimeout(f,n){timers.set(n,f);return n},clearTimeout(n){timers.delete(n)}
 }
 runInNewContext(script,context)
 const done=context.checkMic(button,status,level)
 return {context,events,button,status,level,timers,done,grant:()=>resolve(stream),
  deny:()=>reject({name:'NotAllowedError'}),counts:()=>[stops,closed]}
}
test('microphone denied leaves tap journey available',async()=>{
 const t=setup()
 t.deny()
 await t.done
 assert.match(t.status.textContent,/denied/)
 assert.deepEqual(t.counts(),[0,1])
 t.context.bills()
})
for(const action of ['pagehide','visibilitychange','cancel','timeout','child']){
 test('late microphone grant after '+action,async()=>{
  const t=setup()
  if(action==='cancel')t.button.onclick()
  else if(action==='timeout')t.timers.get(30000)()
  else if(action==='child')t.context.child()
  else {t.context.document.hidden=true;t.events[action]()}
  t.grant()
  await t.done
  assert.deepEqual(t.counts(),[1,1])
  assert.equal(t.timers.size,0)
 })
}
test('synthetic input drives meter then stops after ten seconds',async()=>{
 const t=setup()
 t.grant()
 await t.done
 assert.ok(t.level.value>0)
 t.timers.get(10000)()
 t.events.pagehide()
 assert.equal(t.level.value,0)
 assert.deepEqual(t.counts(),[1,1])
 assert.match(t.status.textContent,/Sound detected/)
})
