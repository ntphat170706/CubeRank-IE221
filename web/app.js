"use strict";
const $=id=>document.getElementById(id);
const seconds=t=>t===-1?"DNF":t===-2?"DNS":t==null?"—":(t/100).toFixed(2).replace(".",",");
const resultText=t=>seconds(t)+(t>0?" giây":"");
const escapeText=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const option=(select,value,label)=>select.add(new Option(label,value));
const sourceNames={demo:"BẢN THỬ NGHIỆM",archive:"KHO KẾT QUẢ WCA",local:"GIẢI NỘI BỘ"};
let profile=null, data=null, rid=null, stream=null, replay=null, serial=0, browsing=false;
const admin=()=>profile?.role==="organizer";

function cube(){
  const color=["#fff","#77e9c2","#8ba6ff","#ffbc64","#ff7c63"];
  const transforms=["matrix(1 .53 0 1 -84 -43)","matrix(1 -.53 0 1 0 1.52)","matrix(1 .53 -1 .53 0 -87.52)"];
  $("cube").innerHTML=transforms.map((t,i)=>'<g transform="'+t+'">'+
    [...["010110141","222242220","330033333"][i]].map((c,k)=>'<rect x="'+k%3*28+'" y="'+Math.floor(k/3)*28+
      '" width="28" height="28" rx="4" stroke="#102343" stroke-width="2.5" fill="'+color[c]+'"/>').join("")+"</g>").join("");
}
async function api(path,method="GET",body){
  const headers={};
  if(body) headers["Content-Type"]="application/json";
  if(profile) headers.Authorization="Bearer "+profile.access_token;
  const res=await fetch("/api"+path,{method,headers,body:JSON.stringify(body),cache:"no-store"});
  const value=await res.json();
  if(!res.ok)throw new Error(typeof value.detail==="string"?value.detail:value.detail?.[0]?.msg||"Dữ liệu không hợp lệ. Kiểm tra lại các trường.");
  return value;
}
function warn(e){
  $("message").hidden=!e;
  $("message").textContent=e?.message||"";
}
function renderRows(){
  const q=$("filter").value.toLocaleLowerCase("vi");
  const rows=data.rows.filter(r=>r.name.toLocaleLowerCase("vi").includes(q));
  $("board").innerHTML=rows.map(r=>{
    const top=r.rank&&r.rank<4;
    const focus=data.round.source==="demo"&&r.name==="Thí sinh K";
    const badge=top?'<span class="medal m'+r.rank+'">'+r.rank+'</span>':r.rank||"—";
    const cells=Array.from({length:data.size},(_,i)=>'<td class="single">'+seconds(r.times[i])+
       (r.penalties[i]?" <small>+2</small>":"")+"</td>").join("");
    const score=r.status==="cutoff"?"Dừng sớm":r.status==="absent"?"Vắng":r.status==="pending"?
      "<small>"+r.times.length+"/"+data.size+" lượt</small>":seconds(r.score_cs);
    const link='<button type="button" class="detail" data-card="'+r.id+'" title="Xem cách tính điểm">'+escapeText(r.name)+'</button>';
    return '<tr class="'+(focus?"focus":"")+'"><td>'+badge+"</td><td>"+link
      +"</td>"+cells+"<td>"+seconds(r.best_cs)+"</td><td>"+score+"</td></tr>";
  }).join("")||'<tr><td colspan="9">Không có thí sinh phù hợp.</td></tr>';
}
$("board").onclick=async event=>{
  const trigger=event.target.closest("[data-card]");
  if(!trigger)return;
  if(replay)pause();
  const round=rid, version=data.version;
  try{
    const result=await api("/rounds/"+round+"/cards/"+trigger.dataset.card+"/explanation?version="+version);
    if(round!==rid)return;
    $("when").textContent=result.format.toUpperCase()+" · Phiên bản "+result.version;
    $("who").textContent=result.name+(result.rank?" · Hạng "+result.rank:"");
    $("attemptDetails").replaceChildren();
    for(const a of result.attempts){
      const line=document.createElement("li");
      const time=document.createElement("strong");
      time.textContent=seconds(a.value_cs)+(a.penalty_cs?" (đã cộng 2 giây)":"");
      line.classList.toggle("counted",a.counted);
      line.append("Lượt "+a.number,time,a.reason);
      $("attemptDetails").append(line);
    }
    $("calculation").textContent=result.calculation;
    $("rankReason").textContent=result.ranking_reason;
    $("explanation").showModal();
  }catch(err){warn(err)}
};
function hero(label,headline,context,tiles){
  $("eyebrow").textContent=label;
  $("headline").textContent=headline;
  $("context").textContent=context;
  $("tiles").innerHTML=tiles.map((s,i)=>'<span class="'+(i===tiles.length-1?"target":"")+'">'+escapeText(s)+"</span>").join("");
}
async function showTarget(candidate,rival){
  const current=data;
  const demo=data.round.source==="demo";
  const name=row=>demo?row.name.replace("Thí sinh ",""):row.name;
  const label="LƯỢT CUỐI · "+candidate.name.toLocaleUpperCase("vi");
  const times=candidate.times.map(seconds);
  hero(label,"Còn một lượt quyết định","Đang tính mốc vượt "+name(rival)+"…",times);
  const query=new URLSearchParams({card_id:candidate.id,rival_id:rival.id,version:current.version});
  const x=await api("/rounds/"+rid+"/chase?"+query);
  if(data!==current)return;
  let title="Cần "+seconds(x.limit_cs)+" giây trở xuống để vượt "+name(rival);
  if(x.wins_even_dnf)title=name(candidate)+" đã chắc chắn vượt "+name(rival);
  else if(x.limit_cs===null)title=name(candidate)+" không thể vượt "+name(rival);
  else times.push("Mốc "+seconds(x.limit_cs));
  hero(label,title,name(rival)+" đạt "+seconds(x.rival_score_cs)+
    " giây. Nếu bằng Ao5, so lượt nhanh nhất của hai thí sinh.",times);
}
// Cố định vòng và phiên bản khi mở hộp thoại, dù bảng bên dưới nhận SSE mới.
let analysisBoard, analysisRequest=0;
$("analyze").onclick=()=>{
  pause();
  analysisBoard=data;
  const {rows,format,version,round}=analysisBoard;
  $("analysis-title").textContent="Phân tích · v"+version;
  const candidates=rows.filter(r=>format==="ao5"&&r.status==="pending"&&r.times.length===4);
  const rivals=rows.filter(r=>r.status==="complete");
  $("threshold").hidden=!candidates.length||!rivals.length;
  $("challenger").replaceChildren();
  $("rival").replaceChildren();
  for(const r of candidates)option($("challenger"),r.id,r.name+" · #"+r.id);
  for(const r of rivals)option($("rival"),r.id,r.name+" · "+seconds(r.score_cs)+" s · #"+r.id);
  const f=round.source==="demo"&&rivals.find(r=>r.name==="Thí sinh F");
  if(f)$("rival").value=f.id;
  $("before").max=$("after").max=round.version;
  $("before").value=Math.max(0,version-1);
  $("after").value=version;
  resetComparison();
  $("changes").textContent="Chọn hai phiên bản từ 0 đến "+round.version+".";
  $("analysis").showModal();
  if(!$("threshold").hidden)showLimit();
};
async function showLimit(){
  const request=++analysisRequest;
  const {round,version}=analysisBoard;
  $("limit").textContent="Đang tính…";
  const query=new URLSearchParams({card_id:$("challenger").value,rival_id:$("rival").value,version});
  try{
    const x=await api("/rounds/"+round.id+"/chase?"+query);
    if(request!==analysisRequest)return;
    if(x.wins_even_dnf)$("limit").textContent="Vẫn vượt đối thủ nếu lượt cuối là DNF.";
    else if(x.limit_cs===null)$("limit").textContent="Không thể vượt đối thủ ở lượt cuối.";
    else $("limit").textContent="Sau phạt tối đa "+seconds(x.limit_cs)+" giây. "+
      (x.limit_cs>200?"Nếu bị phạt +2, thời gian gốc tối đa "+seconds(x.limit_cs-200)+" giây.":
        "Nếu bị phạt +2, không thể vượt đối thủ.");
  }catch(e){if(request===analysisRequest)$("limit").textContent=e.message}
}
$("rival").onchange=$("challenger").onchange=showLimit;

function describeChange({before,after}){
  const item=document.createElement("li");
  const title=document.createElement("strong");
  const rank=row=>row.rank?"hạng "+row.rank:"chưa xếp hạng";
  title.textContent=after.name+" · "+rank(before)+" → "+rank(after);
  const details=[];
  const attempt=(row,i)=>seconds(row.times[i])+(row.penalties[i]?" (+2)":"");
  for(let i=0;i<Math.max(before.times.length,after.times.length);i++){
    if(attempt(before,i)!==attempt(after,i)){
      details.push("Lượt "+(i+1)+": "+attempt(before,i)+" → "+attempt(after,i));
    }
  }
  item.append(title,document.createElement("br"),details.join(" · ")||"Các lượt thi giữ nguyên.");
  return item;
}
let comparisonRequest=0;
function resetComparison(){
  comparisonRequest++;
  $("differences").replaceChildren();
  $("changes").textContent="";
}
$("comparison").oninput=resetComparison;
$("comparison").onsubmit=async event=>{
  event.preventDefault();
  resetComparison();
  const request=comparisonRequest;
  const {round}=analysisBoard;
  const before=$("before").valueAsNumber, after=$("after").valueAsNumber;
  $("changes").textContent="Đang so sánh…";
  try{
    const changes=await api("/rounds/"+round.id+"/compare?"+new URLSearchParams({before,after}));
    if(request!==comparisonRequest)return;
    $("changes").textContent="v"+before+" → v"+after+" · "+
      (changes.length?changes.length+" phiếu có thay đổi.":"Không có thay đổi.");
    $("differences").replaceChildren(...changes.map(describeChange));
  }catch(e){if(request===comparisonRequest)$("changes").textContent=e.message}
};
$("analysis").onclose=()=>{analysisRequest++;comparisonRequest++};

function render(){
  const {rows,round:r,size,version,format,title}=data;
  const ready=rows.filter(x=>x.rank).length;
  const editable=admin()&&r.state==="live"&&!browsing;
  $("label").textContent=sourceNames[r.source]+"   /   "+format.toUpperCase();
  $("name").textContent=title+" · "+r.name;
  $("enter").hidden=$("lock").hidden=!editable;
  $("state").textContent=browsing?"XEM LẠI":r.state==="final"?"ĐÃ CHỐT":r.state==="draft"?"CHUẨN BỊ":"TRỰC TIẾP";
  $("state").className=!browsing&&r.state==="live"?"live":"";
  $("analyze").disabled=r.version===0;
  $("seek").max=r.version;
  $("seek").value=version;
  $("version").textContent="v"+version+" / v"+r.version;
  const recorded=rows.reduce((total,row)=>total+row.times.length,0);
  const total=r.source==="archive"?r.version:rows.length*size;
  $("summary").textContent=recorded+"/"+total+" lượt · "+ready+"/"+rows.length+" đã xếp hạng · Đơn vị giây";
  $("columns").innerHTML="<tr><th>Hạng</th><th>Thí sinh</th>"+
    Array.from({length:size},(_,i)=>'<th class="single">Lượt '+(i+1)+"</th>").join("")+
    "<th>Nhanh nhất</th><th>"+format.toUpperCase()+"</th></tr>";
  $("source").textContent=r.source==="local"?"Cập nhật sau khi ban tổ chức lưu kết quả.":
    "Nguồn · Vietnam Championship 2025. Mã thí sinh và thứ tự nhập được mô phỏng. "+
    (r.source==="demo"?"Mọi điều chỉnh chỉ áp dụng cho bản thử này.":"Kết quả gốc chỉ đọc.");
  const best=rows.find(x=>x.rank===1);
  const entrant=rows.find(x=>x.times.length===size-1&&x.status==="pending")||best||rows.find(x=>x.status==="pending");
  const k=rows.find(x=>x.name==="Thí sinh K");
  const f=rows.find(x=>x.name==="Thí sinh F");
  const slots=row=>Array.from({length:size},(_,i)=>seconds(row.times[i]));
  if(r.source==="demo"&&k.times.length===4&&f.status==="complete"){
    showTarget(k,f).catch(warn);
  }else if(r.source==="demo"&&k.rank&&f.rank){
    hero("KẾT QUẢ ĐỐI ĐẦU · K VÀ F","K đứng hạng "+k.rank+" · "+resultText(k.score_cs),
     k.score_cs>0&&k.score_cs===f.score_cs?"Bằng Ao5. Lượt tốt nhất của K là "+seconds(k.best_cs)+" và F là "+seconds(f.best_cs)+" giây.":
     "Thí sinh F đạt "+resultText(f.score_cs)+" và xếp hạng "+f.rank+".",slots(k));
  }else if(format==="ao5"&&entrant?.status==="pending"&&entrant.times.length===4&&best?.status==="complete"){
    showTarget(entrant,best).catch(warn);
  }else if(rows.length&&rows.every(x=>x.status==="absent")){
    hero("VẮNG THI","Không có thí sinh được xếp hạng","Tất cả thí sinh đều có DNS ở mọi lượt.",[]);
  }else if(entrant){
    hero(entrant.rank?"DẪN ĐẦU":"ĐANG THI",entrant.name+(entrant.rank?" · "+seconds(entrant.score_cs)+(entrant.score_cs>0?" giây":""):""),
     entrant.status==="pending"?"Đã ghi nhận "+entrant.times.length+"/"+size+" lượt. Đủ lượt mới xếp hạng.":"Thành tích đơn tốt nhất · "+seconds(entrant.best_cs),slots(entrant));
  }else hero("CHƯA BẮT ĐẦU","Đang chuẩn bị vòng thi","Ban tổ chức cần chốt danh sách dự thi.",[]);
  renderRows();
  $("content").hidden=false;
}
async function load(version=null){
  const request=++serial;
  const next=await api("/rounds/"+rid+"/rankings"+(version===null?"":"?version="+version));
  if(request!==serial)return;
  data=next;
  warn(null);
  render();
}
function pause(){clearInterval(replay);replay=null;$("play").textContent="▶ Phát lại"}
async function watch(id){
  pause();stream?.close();browsing=false;rid=+id;
  $("pick").value=rid;$("content").hidden=true;$("filter").value="";
  history.replaceState(null,"","?round="+rid);
  try{
    const requested=rid;
    await load();
    if(rid!==requested||!data||data.round.id!==requested)return;
    if(data.round.state==="live"&&data.round.visibility==="public"){
      stream?.close();
      const channel=new EventSource("/api/rounds/"+requested+"/stream");
      stream=channel;
      channel.onmessage=evt=>{
        if(stream!==channel)return;
        const [v,state]=evt.data.split(",");
        if(state==="final")channel.close();
        if(!browsing&&(+v!==data.round.version||state!==data.round.state))load().catch(warn);
      };
    }
  }catch(e){$("name").textContent="Vòng chưa công bố";warn(e)}
}
async function catalog(prefer){
  const c=await api("/catalog");
  $("pick").replaceChildren();
  const rounds=c.rounds.filter(r=>admin()||r.state==="final"||r.state==="live"&&r.visibility==="public");
  for(const r of rounds){
    const shortTitle=r.source==="archive"?"VN 2025":r.source==="demo"?"Demo #"+r.competition_id:r.competition;
    option($("pick"),r.id,shortTitle+" · "+c.formats[r.code][0]+" · "+r.name);
  }
  $("copy").hidden=!admin();
  $("auth").textContent=profile?"Đăng xuất · "+profile.name:"Đăng nhập";
  if(rounds.length)await watch(rounds.find(r=>r.id===prefer)?.id??rounds[0].id);
  else {$("name").textContent="Chưa có vòng thi";$("content").hidden=true}
}
$("pick").onchange=e=>watch(e.target.value);
$("filter").oninput=renderRows;
$("now").onclick=()=>watch(rid);
$("seek").oninput=e=>{pause();browsing=true;load(+e.target.value).catch(warn)};
$("play").onclick=()=>{
  if(replay){pause();return}
  browsing=true;
  let v=0;
  const end=data.round.version;
  $("play").textContent="Ⅱ Tạm dừng";
  replay=setInterval(()=>{
    v=Math.min(end,v+Math.ceil(end/100));
    load(v).catch(warn);
    if(v>=end)pause();
  },300);
};
$("auth").onclick=async()=>{
  if(!profile)return $("login").showModal();
  try{await api("/auth/logout","POST")}catch(e){warn(e)}
  profile=null;
  await catalog(rid);
};
$("credentials").onsubmit=async e=>{
  e.preventDefault();
  try{
    profile=await api("/auth/login","POST",{username:$("user").value,password:$("pass").value});
    $("credentials").reset();$("login-error").textContent="";$("login").close();
    await catalog(rid);
  }catch(e){$("login-error").textContent=e.message}
};
$("copy").onclick=async()=>{
  try{const copy=await api("/demo","POST");await catalog(copy.round_id)}catch(e){warn(e)}
};
$("lock").onclick=async()=>{
  if(!confirm("Chốt vòng thi? Sau khi chốt không thể nhập hoặc sửa điểm."))return;
  try{await api("/rounds/"+rid+"/finalize","POST",{version:data.version});await watch(rid)}catch(e){warn(e)}
};
document.querySelectorAll(".close").forEach(b=>b.onclick=()=>b.closest("dialog").close());
let snapshot;
const selected=()=>snapshot.rows.find(row=>row.id===+$("candidate").value);
function kind(){ $("seconds").disabled=["DNS","DNF"].includes($("kind").value) }
function editFields(){
  const row=selected(),idx=+$("attempt").value-1,t=row.times[idx];
  $("note").hidden=t==null;$("reason").required=t!=null;$("reason").value="";
  $("kind").value=t<0?seconds(t):String(row.penalties[idx]||0);
  $("seconds").value=t>0?seconds(t-row.penalties[idx]):"";
  kind();
}
function candidates(){
  const row=selected(),sel=$("attempt");
  sel.replaceChildren();
  if(row.times.length<snapshot.size)option(sel,row.times.length+1,"Nhập lượt "+(row.times.length+1));
  row.times.forEach((t,i)=>option(sel,i+1,"Sửa lượt "+(i+1)+" · "+seconds(t)));
  editFields();
}
$("candidate").onchange=candidates;
$("attempt").onchange=editFields;$("kind").onchange=kind;
$("enter").onclick=()=>{
  snapshot=data;
  $("candidate").replaceChildren();
  const sorted=[...snapshot.rows].sort((a,b)=>a.times.length-b.times.length);
  for(const r of sorted)option($("candidate"),r.id,r.name+" · Phiếu #"+r.id);
  candidates();$("error").textContent="";$("editor").showModal();
};
$("solve").onsubmit=async e=>{
  e.preventDefault();
  const value=$("seconds").value.trim().replace(",",".");
  const status=$("kind").value,number=+$("attempt").value;
  const body={version:snapshot.version};
  if(status==="DNF"||status==="DNS")body.status=status;
  else{
    if(!/^\d{1,3}(\.\d{1,2})?$/.test(value)){$("error").textContent="Nhập số giây, tối đa 2 chữ số thập phân.";return}
    body.raw_cs=Math.round(Number(value)*100);body.penalty_cs=Number(status);
  }
  const edit=number<=selected().times.length;
  if(edit)body.reason=$("reason").value;
  try{
    await api("/rounds/"+snapshot.round.id+"/cards/"+selected().id+"/attempts"+(edit?"/"+number:""),edit?"PUT":"POST",body);
    $("editor").close();await watch(rid);
  }catch(err){$("error").textContent=err.message}
};
cube();
catalog(Number(new URLSearchParams(location.search).get("round"))).catch(warn);
