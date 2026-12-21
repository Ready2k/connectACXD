import {DefaultDeviceController,DefaultMeetingSession,MeetingSessionConfiguration,NoOpLogger} from 'amazon-chime-sdk-js'

const el = selector => document.querySelector(selector)
const start=el('#start'), mute=el('#mute'), end=el('#end'), status=el('section')
const say = message => { status.textContent=message }
let stream, session, devices, timer, closed=false, submitted=false
const post = path => fetch(path,{method:'POST',headers:{'X-Junior':'call'},keepalive:true,signal:AbortSignal.timeout(15000)})

function close(message){
 if(closed)return
 closed=true
 clearTimeout(timer)
 stream?.getTracks().forEach(track=>track.stop())
 if(submitted)post('/stop').catch(()=>{})
 mute.hidden=end.hidden=true
 say(message)
 session?.audioVideo.stop()
 session?.destroy().catch(()=>{})
 devices?.destroy().catch(()=>{})
}
end.onclick=()=>close('Call ended. Microphone off.')
window.addEventListener('pagehide',()=>close('Session closed.'))
mute.onclick=()=>{
 const av=session.audioVideo
 if(av.realtimeIsLocalAudioMuted())av.realtimeUnmuteLocalAudio()
 else av.realtimeMuteLocalAudio()
 mute.textContent=av.realtimeIsLocalAudioMuted()?'Unmute':'Mute'
}
start.onclick=async()=>{
 start.hidden=true
 end.hidden=false
 say('Allow microphone access to continue.')
 try{
  stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true},video:false})
  if(closed){stream.getTracks().forEach(track=>track.stop());return}
  stream.getAudioTracks()[0].onended=()=>close('Microphone disconnected.')
  say('Connecting to Amazon Connect…')
  submitted=true
  timer=setTimeout(()=>close('Time limit reached. Microphone off.'),90000)
  const response=await post('/start')
  if(!response.ok)throw Error()
  const {Meeting,Attendee}=await response.json()
  if(closed)return
  const log=new NoOpLogger()
  devices=new DefaultDeviceController(log)
  session=new DefaultMeetingSession(new MeetingSessionConfiguration(Meeting,Attendee),log,devices)
  const av=session.audioVideo
  av.addObserver({
   audioVideoDidStart(){if(!closed){say('Connected. Your microphone is on.');mute.hidden=false}},
   audioVideoDidStop(){close('Call ended. Microphone off.')}
  })
  await av.startAudioInput(stream)
  if(closed)return
  await av.bindAudioElement(el('audio'))
  if(!closed)av.start()
 }catch{
  close(submitted?'Could not connect. Microphone off.':'Microphone unavailable. No call placed. Reload to retry.')
 }
}
fetch('/ready').then(r=>{
 if(!r.ok)throw Error()
 say('Ready. Your microphone is off.')
 start.disabled=false
}).catch(()=>say('Calling is unavailable. Your microphone is off.'))
