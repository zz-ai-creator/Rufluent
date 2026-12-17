// Link activations along the declaration tree before portal placement.
module.exports=function routeClicks(src,tokenize,types,exports,actions){
 const definitions=new Map();
 const tokens=tokenize(src),v=i=>tokens[i]?.v;
 const targets=new Set(['RLink','RFluentButton','RToggleButton','RMenuButton','RCompoundButton','RSplitButton']);
 const native=new Set([...targets].map(t=>types.get(t)).filter(Boolean));
 for(const [name,info] of types)if(native.has(info))targets.add(name);
 for(const name of actions)targets.add(name);
 const stack=[],controls=[],edits=[];
 let serial=0;
 for(let i=0;i<tokens.length;i++){
  if(v(i)==='}'){stack.pop();continue}
  if(v(i)==='{'){
   const type=v(i-1);
   const node={type,id:v(i-2)===':='?v(i-3):null,pos:tokens[i-1].at};
   if(!stack.length&&['component','inherits'].includes(v(i-2))){
    node.name=v(i-2)==='component'?type:v(i-3);
    node.at=tokens[i].at+1;
    if(!['Window','Dialog'].includes(type))definitions.set(node.name,node);
   }else if(stack[0]?.name&&(targets.has(type)||type==='TouchArea'||types.has(type))){
    controls.push({node,at:tokens[i].at+1,owner:stack[0],portal:stack.some(a=>a.type==='RPortal'),
     path:stack.filter(a=>a.type==='RPortalMountNodeProvider')});
   }
   stack.push(node);
   continue;
  }
  const parent=stack.at(-1);
  if(parent?.type==='TouchArea'){
   if(v(i)==='property'&&v(i+1)==='<'&&v(i+3)==='>'){
    if(v(i+4)==='click-id')parent.declaredId=true;
    if(v(i+4)==='stop-click-propagation')parent.declaredStop=true;
   }
   if(v(i)==='clicked'&&v(i-1)!=='.'&&(v(i+1)==='='||v(i+1)==='('&&v(i+2)===')'&&v(i+3)==='=')){
    parent.clicked=tokens[i].at;
   }
   if(v(i+1)===':'&&['click-id','stop-click-propagation'].includes(v(i)))parent[v(i)]=true;
  }
  if(parent?.type==='RPortalMountNodeProvider'&&['capture-click','bubble-click'].includes(v(i))&&v(i+1)==='('){
   parent[v(i)]=true;
  }
 }
 // Discover leaf actions first, then expose only reachable relay chains.
 const direct=t=>targets.has(t)||t==='TouchArea';
 const routes=t=>direct(t)||definitions.get(t)?.actions||types.get(t)?.clickRelay;
 let changed=true;
 while(changed){
  changed=false;
  for(const {owner,node} of controls)if(!owner.actions&&routes(node.type)){
   owner.actions=true;
   changed=true;
  }
 }
 for(const [name,def] of definitions)if(def.actions&&exports.has(name)){
  exports.get(name).clickRelay=true;
  def.relay=true;
 }
 changed=true;
 while(changed){
  changed=false;
  for(const {owner,node,portal} of controls){
   const child=definitions.get(node.type);
   if((owner.relay||portal)&&child?.actions&&!child.relay){
    child.relay=true;
    changed=true;
   }
  }
 }
 for(const def of definitions.values())if(def.relay)
  edits.push([def.at,' callback vm-portal-capture(string) -> bool; callback vm-portal-bubble(string);']);
 for(const {node,at,path,owner,portal} of controls){
  if(!(portal||owner.relay)||!routes(node.type))continue;
  const listeners=path.filter(a=>a['capture-click']||a['bubble-click']);
  if(!owner.relay&&!listeners.length&&!node['click-id']&&!node['stop-click-propagation'])continue;
  for(const a of listeners)if(!a.id){
   do{a.id='vm-click-scope-'+(++serial)}while(src.includes(a.id));
   edits.push([a.pos,a.id+' := ']);
  }
  let capture=listeners.filter(a=>a['capture-click']).map(a=>a.id+'.capture-click(target)').join(' || ');
  let bubble=listeners.reverse().filter(a=>a['bubble-click']).map(a=>'if '+a.id+'.bubble-click(target) { return; }').join(' ');
  if(owner.relay){
   capture='root.vm-portal-capture(target)'+(capture?' || '+capture:'');
   bubble+=' root.vm-portal-bubble(target);';
  }
  if(node.type==='TouchArea'){
   // Keep the target in its own callback. A local return must not cancel bubbling.
   let prefix='vm-portal-';
   while(src.replaceAll('_','-').includes(prefix+'clicked'))prefix='vm-portal-'+(++serial)+'-';
   if(node.clicked!==undefined)edits.push([node.clicked,prefix]);
   const id=node['click-id']?'':': '+JSON.stringify(node.id||'');
   edits.push([at,(node.declaredId?'':' private property <string> click-id'+id+';')+
    (node.declaredStop?'':' private property <bool> stop-click-propagation;')+
    (node.clicked!==undefined?' callback '+prefix+'clicked();':'')+
    ' clicked => { let target = self.click-id; '+
    (capture?'if '+capture+' { return; } ':'')+
    (node.clicked!==undefined?'self.'+prefix+'clicked(); ':'')+
    (bubble?'if !self.stop-click-propagation { '+bubble+' }':'')+' }']);
   continue;
  }
  const prefix=direct(node.type)?' route-':' vm-portal-';
  edits.push([at,(capture?prefix+'capture(target) => { return '+capture+'; }':'')+
   (bubble?prefix+'bubble(target) => { '+bubble+' }':'')]);
 }
 for(const [at,text] of edits.sort((a,b)=>b[0]-a[0]))src=src.slice(0,at)+text+src.slice(at);
 return src;
};

// Follow public callback declarations through the names visible in each file.
// Resolve imports lazily so unrelated visual dependencies stay out of the watcher.
const capture=1,bubble=2;
module.exports.contracts=function contracts(src,tokenize,resolve){
 const tokens=tokenize(src),v=i=>tokens[i]?.v;
 const bindings=new Map(),published=new Map(),result=new Map();
 let depth=0,component;
 for(let i=0;i<tokens.length;i++){
  if(!depth&&(v(i)==='import'||v(i)==='export')&&v(i+1)==='{'){
   const expose=v(i)==='export',names=[];
   let j=i+2;
   while(j<tokens.length&&v(j)!=='}'){
    if(v(j)===','){j++;continue}
    const key=v(j++);
    let alias=key;
    if(v(j)==='as'){alias=v(j+1);j+=2}
    names.push([key,alias]);
   }
   const spec=v(j+1)==='from'?src.slice(tokens[j+2].at+1,tokens[j+2].at+v(j+2).length-1):null;
   for(const [key,alias] of names)(expose?published:bindings).set(alias,{key,spec});
   i=j;
   continue;
  }
  if(!depth&&v(i)==='export'&&v(i+1)==='*'&&v(i+2)==='from'){
   const spec=src.slice(tokens[i+3].at+1,tokens[i+3].at+v(i+3).length-1);
   for(const [key,flags] of resolve(spec))result.set(key,flags);
  }
  if(!depth&&v(i)==='component'){
   const key=v(i+1);
   component={key:v(i+2)==='inherits'?v(i+3):null,flags:0};
   bindings.set(key,component);
   if(v(i-1)==='export')published.set(key,{key});
  }
  if(v(i)==='{')depth++;
  if(v(i)==='}'&&--depth===0)component=null;
  if(depth!==1||!component||v(i)!=='callback')continue;
  const signature=tokens.slice(i+1,i+9).map(t=>t.v).join('');
  if(signature==='route-capture(string)->bool;')component.flags|=capture;
  if(signature.startsWith('route-bubble(string);'))component.flags|=bubble;
 }
 for(const [alias,entry] of published){
  const seen=new Set();
  let flags=0;
  for(let ref=entry;ref&&!seen.has(ref);ref=bindings.get(ref.key)){
   seen.add(ref);
   flags|=ref.flags||0;
   if(flags===3)break;
   if(ref.spec){flags|=resolve(ref.spec).get(ref.key)||0;break}
  }
  if(flags)result.set(alias,flags);
 }
 return result;
};
