// Run after inherited bindings are resolved. Target names are local to one component.
module.exports=function mountPortals(src,tokenize){
 if(!src.includes('RPortal'))return src;
 const tokens=tokenize(src),v=i=>tokens[i]?.v,at=i=>tokens[i].at;
 const scopes=[],stack=[];
 for(let i=0;i<tokens.length;i++){
  if(v(i)==='}'){const node=stack.pop();node.end=i;continue}
  const parent=stack.at(-1);
  if(parent&&['RPortal','RPortalMountNodeProvider'].includes(parent.type)&&v(i)==='mount-node'&&v(i+1)===':'){
   assertTarget(!parent.target,'duplicate mount-node');
   const paths=new Map();
   const excluded=[];
   let cursor=i+2;
   function add(key,test){
    assertTarget(/^[a-zA-Z][\w-]*$/.test(key),'expected a mount-node identifier');
    const previous=paths.get(key);
    paths.set(key,previous?'('+previous+') || ('+test+')':test);
   }
   // Resolve a chain of conditional targets to mutually exclusive Slint branches.
   while(v(cursor+1)!==';'){
    let q=cursor;
    while(q<tokens.length&&!['?',';','{','}'].includes(v(q)))q++;
    assertTarget(q>cursor&&v(q)==='?'&&v(q+2)===':','expected condition ? target : fallback');
    const test='('+src.slice(at(cursor),at(q)).trim()+')';
    add(v(q+1),[...excluded,test].join(' && '));
    excluded.push('!'+test);
    cursor=q+3;
   }
   add(v(cursor),excluded.join(' && '));
   parent.target=paths;
   parent.erase=[at(i),at(cursor+1)+1,''];
   i=cursor+1;
  }
  if(v(i)!=='{')continue;
  const named=v(i-2)===':=';
  const node={parent,type:v(i-1),id:named?v(i-3):null,start:i-(named?3:1),children:[],inserts:[]};
  if(parent)parent.children.push(node);
  else if(v(i-2)==='inherits'||v(i-2)==='component')scopes.push(node);
  stack.push(node);
 }
 function assertTarget(ok,msg){if(!ok)throw new Error('Portal: '+msg)}
 const edits=[];
 for(const scope of scopes){
  const names=new Map([['root',scope]]),moves=[];
  // Group removals by the nearest moving ancestor. Each source span is
  // emitted once, even when a child mounts outside its parent's target.
  function addFrame(frames,element){
   const begin=at(element.start);
   if(v(element.start-1)!==':')return begin;
   let k=element.start-2;
   while(k>=0&&![';','{','}'].includes(v(k)))k--;
   const keyword=v(k+1),start=at(k+1);
   assertTarget(['if','for'].includes(keyword),'invalid portal condition');
   if(keyword==='for')frames.push({repeat:src.slice(start,begin)});
   else{
    const guard=src.slice(at(k+2),at(element.start-1)).trim(),last=frames.at(-1);
    if(last?.guard)frames[frames.length-1]={guard:'('+last.guard+') && ('+guard+')'};
    else frames.push({guard});
   }
   return start;
  }
  function visit(node,target,owner){
   if(node.id)names.set(node.id,node);
   const local=owner?owner.changes:edits;
   if(node.type==='RPortalMountNodeProvider'){
    if(node.erase)local.push(node.erase);
    target=node.target||target;
   }
   if(node.type==='RPortal'){
    // Preserve lexical order for item and index references in inner guards.
    node.frames=owner?owner.frames.slice():[];
    const parents=[];
    for(let a=node.parent;a&&a!==scope&&a!==owner;a=a.parent)parents.push(a);
    for(const parent of parents.reverse())addFrame(node.frames,parent);
    const begin=at(node.start),start=addFrame(node.frames,node);
    node.changes=node.erase?[node.erase]:[];
    node.begin=begin;
    local.push([start,at(node.end)+1,'']);
    moves.push([node,node.target||target]);
    owner=node;
   }
   for(const child of node.children)visit(child,target,owner);
  }
  for(const child of scope.children)visit(child,new Map([['root','']]),null);
  for(const [node,targets] of moves)for(const [key,guard] of targets){
   const dest=names.get(key);
   assertTarget(dest,'unknown mount-node '+key);
   for(let a=dest;a;a=a.parent)assertTarget(a.type!=='RPortal','cyclic or nested mount-node '+key);
   let body=src.slice(node.begin,at(node.end)+1);
   for(const [a,b] of node.changes.sort((x,y)=>y[0]-x[0])){
    body=body.slice(0,a-node.begin)+body.slice(b-node.begin);
   }
   const frames=node.frames.slice();
   if(targets.size>1){
    const last=frames.at(-1);
    if(last?.guard)frames[frames.length-1]={guard:'('+last.guard+') && ('+guard+')'};
    else frames.push({guard});
   }
   for(let i=frames.length-1;i>=0;i--){
    const frame=frames[i];
    // Slint allows one condition or repeater per element. Transparent containers
    // retain the target coordinate system without clipping or handling input.
    if(i<frames.length-1){
     body='Rectangle { x:0px; y:0px; width:100%; height:100%; z:1000000; '+body+' }';
    }
    body=(frame.guard?'if '+frame.guard+': ':frame.repeat)+body;
   }
   dest.inserts.push(body);
  }
  for(const dest of names.values())if(dest.inserts.length)edits.push([at(dest.end),at(dest.end),'\n    '+dest.inserts.join('\n    ')+'\n']);
 }
 for(const [a,b,text] of edits.sort((a,b)=>b[0]-a[0]))src=src.slice(0,a)+text+src.slice(b);
 return src;
};
