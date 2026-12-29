export default function({parentElement, data, setTriggerValue}) {
  const svg = parentElement.querySelector("svg")
  const {x,y,cut,lo,hi} = data
  const w=Math.max(280,svg.clientWidth), h=228, p=24
  const pos=v=>p+(w-2*p)*(v-lo)/(hi-lo)
  svg.setAttribute('viewBox', '0 0 '+w+' '+h)
  const top = y.reduce((a,b)=>Math.max(a,b),0)
  svg.querySelector("path").setAttribute("d",x.map((v,i)=>(i?"L":"M")+pos(v)+","+(194-148*y[i]/top)).join(" "))
  svg.querySelectorAll(".apex").forEach(e=>e.remove())
  let end=-1
  for(const [id,rt] of [...data.apices].sort((a,b)=>a[1]-b[1])){
    const mid=pos(rt), value=id+" · "+rt, span=value.length*3
    if(mid-span<end || mid+span>w)continue
    const label=document.createElementNS("http://www.w3.org/2000/svg","text")
    label.setAttribute("class","apex")
    label.setAttribute("x",mid)
    label.setAttribute("y",207)
    label.setAttribute("text-anchor","middle")
    label.setAttribute("font-size","10")
    label.setAttribute("fill","#155257")
    label.textContent=value
    svg.append(label)
    end=mid+span+4
  }
  const mark=svg.querySelector("g")
  const text=svg.querySelector("text")
  const show=v=>{
    mark.setAttribute("transform","translate("+pos(v)+",0)")
    text.setAttribute("x",Math.min(w-48,Math.max(48,pos(v))))
    text.textContent=String(v)
  }
  show(cut)
  let current=cut
  const move=e=>{
    if(!mark.hasPointerCapture(e.pointerId))return
    const rect=svg.getBoundingClientRect()
    const f=((e.clientX-rect.left)*w/rect.width-p)/(w-2*p)
    current=Number(Math.min(1000,hi,Math.max(-1000,lo,lo+f*(hi-lo))).toFixed(6))
    show(current)
  }
  mark.ontouchstart=e=>e.preventDefault()
  mark.onpointerdown=e=>{mark.setPointerCapture(e.pointerId);e.preventDefault()}
  mark.onpointermove=move
  mark.onpointercancel=()=>show(cut)
  mark.onpointerup=e=>{
    move(e)
    mark.releasePointerCapture(e.pointerId)
    if(current!==cut)setTriggerValue("boundary",current)
  }
}
