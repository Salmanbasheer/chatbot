const $ = s => document.querySelector(s);
let conversationId = null;
const modules = {
 learn:["Learning Centre","Use the AI Assistant to learn languages and academic subjects from beginner level. Ask for lessons, exercises, quizzes and feedback."],
 coding:["Coding Lab","Plan and learn programming projects in C, C++, Python, Java and JavaScript. The AI can explain code and debugging steps. A secure executable code runner will be added in a later phase."],
 database:["Database Lab","Learn SQL, MySQL, Oracle and database design. Ask for schema design, ER diagrams, query explanations and practice exercises."],
 office:["Microsoft 365","Learn Word, Excel, PowerPoint, Outlook and Access with practical step-by-step tutorials."],
 website:["Website Studio","Describe a website you want to build. ChatBot can help plan pages, generate source files and explain how to preview and deploy them. Live isolated previews are a later milestone."],
 "3d":["3D Studio","Plan 3D scenes and learn Three.js or Blender workflows. Model generation and export tools will be added in a later milestone." ]
};
function showView(view){
 document.querySelectorAll('.nav').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
 $('#chatView').classList.toggle('hidden',view!=='chat'); $('#otherView').classList.toggle('hidden',view==='chat');
 if(view==='chat'){ $('#pageTitle').textContent='AI Assistant'; return; }
 const other=$('#otherView'); other.innerHTML='';
 if(modules[view]){
   const [title,desc]=modules[view]; $('#pageTitle').textContent=title;
   other.innerHTML=`<div class="page-card"><p class="eyebrow">WORKSPACE MODULE</p><h2>${title}</h2><p>${desc}</p><p>Start a focused conversation with your assistant about this subject.</p><button class="primary" id="askModule">Ask the AI assistant</button></div>`;
   $('#askModule').onclick=()=>{showView('chat');$('#messageInput').value=`Help me use ${title}. Start from zero and guide me step by step.`;$('#messageInput').focus()};
 } else if(view==='projects'){ $('#pageTitle').textContent='My Projects'; renderProjects(); }
 else if(view==='memory'){ $('#pageTitle').textContent='Memory'; renderMemories(); }
}
document.querySelectorAll('.nav').forEach(b=>b.addEventListener('click',()=>showView(b.dataset.view)));
document.querySelectorAll('.suggestion').forEach(b=>b.addEventListener('click',()=>{ $('#messageInput').value=b.dataset.prompt; $('#messageInput').focus(); }));
$('#newChat').onclick=()=>{conversationId=null;$('#messages').innerHTML='';$('#welcome').classList.remove('hidden');$('#messageInput').focus()};
function addMessage(role,text){
 $('#welcome').classList.add('hidden');
 const div=document.createElement('div');div.className='msg '+role;
 const avatar=document.createElement('div');avatar.className='avatar';avatar.textContent=role==='user'?'Y':'✦';
 const bubble=document.createElement('div');bubble.className='bubble';bubble.textContent=text;
 div.append(avatar,bubble);$('#messages').append(div);$('#messages').scrollTop=$('#messages').scrollHeight;return bubble;
}
$('#chatForm').addEventListener('submit',async e=>{
 e.preventDefault();const input=$('#messageInput'),message=input.value.trim();if(!message)return;
 input.value='';addMessage('user',message);const wait=addMessage('assistant','Thinking…');$('#sendBtn').disabled=true;
 try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,conversation_id:conversationId})});
 const data=await r.json();if(!r.ok)throw new Error(data.detail||'Request failed');conversationId=data.conversation_id;wait.textContent=data.answer;
 }catch(err){wait.textContent='I could not get an AI response: '+err.message+'\n\nCheck that your AI provider is running and configured. See README.md for setup.'}
 finally{$('#sendBtn').disabled=false;input.focus()}
});
$('#messageInput').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#chatForm').requestSubmit()}});
async function renderProjects(){
 const host=$('#otherView');host.innerHTML=`<div class="page-card"><h2>Project tracker</h2><p>Keep your learning and development projects organized.</p><input class="field" id="pname" placeholder="Project name"><input class="field" id="pdesc" placeholder="Short description"><button class="primary" id="addProject">＋ Add project</button><div id="projectList"></div></div>`;
 async function load(){const list=await fetch('/api/projects').then(r=>r.json());$('#projectList').innerHTML=list.length?list.map(p=>`<div class="item">${escapeHtml(p.name)}<small>${escapeHtml(p.description||'No description')}</small></div>`).join(''):'<p class="muted">No projects yet.</p>'}
 $('#addProject').onclick=async()=>{const name=$('#pname').value.trim();if(!name)return;await fetch('/api/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,description:$('#pdesc').value})});$('#pname').value='';$('#pdesc').value='';load()};load();
}
async function renderMemories(){
 const host=$('#otherView');host.innerHTML=`<div class="page-card"><h2>Saved memory</h2><p>Add information you want the assistant to consider in future conversations. You can review and delete saved items here.</p><input class="field" id="mcat" placeholder="Category (e.g. learning preference)" value="general"><input class="field" id="mcontent" placeholder="Memory to save"><button class="primary" id="saveMemory">Save memory</button><div id="memoryList"></div></div>`;
 async function load(){const list=await fetch('/api/memories').then(r=>r.json());$('#memoryList').innerHTML=list.length?list.map(m=>`<div class="item">${escapeHtml(m.content)}<small>${escapeHtml(m.category)} · <a href="#" data-delete="${m.id}">Delete</a></small></div>`).join(''):'<p class="muted">No saved memories yet.</p>';$('#memoryList').querySelectorAll('[data-delete]').forEach(a=>a.onclick=async e=>{e.preventDefault();await fetch('/api/memories/'+a.dataset.delete,{method:'DELETE'});load()})}
 $('#saveMemory').onclick=async()=>{const content=$('#mcontent').value.trim();if(!content)return;await fetch('/api/memories',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:$('#mcat').value,content})});$('#mcontent').value='';load()};load();
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
fetch('/api/health').then(r=>r.json()).then(x=>console.log('ChatBot ready',x)).catch(()=>{});
