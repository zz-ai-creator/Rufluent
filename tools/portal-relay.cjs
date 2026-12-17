// Expand child-owned layers after provider bindings, before physical placement.
module.exports=function relayPortals(src,tokenize,types){
 if(!/@\s*outer\b/.test(src)&&![...types.values()].some(t=>t.layers))return src;
 const tokens=tokenize(src),v=i=>tokens[i]?.v,at=i=>tokens[i].at;
 const stack=[],instances=[],edits=[];
 const fail=message=>{throw new Error('Portal: '+message)};
 for(let i=0;i<tokens.length;i++){
  if(v(i)==='{'){
   const type=v(i-1),name=v(i-2)==='inherits'?v(i-3):type;
   const node={type,name,start:i-1,open:i,parent:stack.at(-1)};
   if(stack.length)instances.push(node);
   stack.push(node);
  }else if(v(i)==='}'){
   const node=stack.pop();
   node.end=i;
   if(!node.outer)continue;
   if(node.type==='RPortalMountNodeProvider'){
    edits.push([...node.outer,'']);
    continue;
   }
   const owner=node.parent;
   if(!owner||owner.parent||!types.has(owner.name))fail('@outer needs a direct component child');
   let start=node.start;
   if(v(start-1)===':=')fail('an @outer portal must be anonymous');
   if(v(start-1)===':'){
    while(start>0&&![';','{','}'].includes(v(start-1)))start--;
    if(!['if','for'].includes(v(start)))fail('invalid @outer condition');
   }
   const text=src.slice(at(start),node.outer[0])+src.slice(node.outer[1],at(i)+1);
   (types.get(owner.name).layers??=[]).push(text);
   edits.push([at(start),at(i)+1,'']);
  }else if(v(i)==='mount-node'&&v(i+1)===':'&&v(i+2)==='@'&&v(i+3)==='outer'){
   const node=stack.at(-1);
   if(node?.hasTarget)fail("duplicate mount-node");
   if(!['RPortal','RPortalMountNodeProvider'].includes(node?.type)||node.outer||v(i+4)!==';')fail('invalid @outer declaration');
   node.outer=[at(i),at(i+4)+1];
  }else if(v(i)==='mount-node'&&v(i+1)===':'&&stack.length){
   const node=stack.at(-1);
   if(node.outer)fail('duplicate mount-node');
   node.hasTarget=true;
  }
 }
 // Process local definitions in dependency order. Imported component metadata
 // already contains its relayed layers, including any intermediate aliases.
 const scopes=new Map();
 for(const node of instances){
  let scope=node;
  while(scope.parent)scope=scope.parent;
  node.scope=scope;
  if(!scopes.has(scope.name))scopes.set(scope.name,[]);
  scopes.get(scope.name).push(node);
 }
 const done=new Set(),active=new Set();
 function expand(name){
  if(done.has(name)||!scopes.has(name))return;
  if(active.has(name))fail('recursive component '+name);
  active.add(name);
  const reserved=new Set(tokens.map(t=>t.v));
  for(const node of scopes.get(name)){
   expand(node.type);
   const layers=types.get(node.type)?.layers;
   if(!layers)continue;
   const id=v(node.start-2);
   if(v(node.start-1)!==':='||!id)fail(node.type+' requires a named instance for @outer');
   let route;
   for(let a=node;a?.parent;a=a.parent){
    if(a.type==='RPortal'||v(a.start-1)===':'||(v(a.start-1)===':='&&v(a.start-3)===':')){
     fail('place @outer owners outside portals, conditional and repeated scopes');
    }
    if(!route&&a.type==='RPortalMountNodeProvider')route=a;
   }
   const forward=!!route?.outer;
   const owner=types.get(node.scope.name);
   if(forward&&!owner)fail('an @outer provider needs an enclosing child component');
   const aliases=new Map();
   const names=new Map();
   const bodies=layers.map(layer=>{
    const words=tokenize(layer);
    for(let j=words.length-3;j>=0;j--){
     if(words[j].v!=='root'||words[j+1].v!=='.'||words[j-1]?.v==='.')continue;
     const pos=words[j].at;
     if(!forward){
      layer=layer.slice(0,pos)+id+layer.slice(pos+4);
      continue;
     }
     const member=words[j+2].v;
     if(!names.has(member)){
      const base='vm-portal-'+id+'-'+member;
      let alias=base,n=1;
      while(reserved.has(alias))alias=base+'-'+n++;
      reserved.add(alias);
      names.set(member,alias);
     }
     const alias=names.get(member);
     const kind=words[j+3]?.v==='('?'callback':'out property';
     aliases.set(alias,kind+' '+alias+' <=> '+id+'.'+member+';');
     layer=layer.slice(0,pos)+'root.'+alias+layer.slice(words[j+2].at+member.length);
    }
    return layer;
   });
   if(forward){
    (owner.layers??=[]).push(...bodies);
    edits.push([at(node.scope.end),at(node.scope.end),'\n'+[...aliases.values()].join('\n')+'\n']);
   }else{
    edits.push([at(node.end),at(node.end),'\n'+bodies.join('\n')+'\n']);
   }
  }
  active.delete(name);
  done.add(name);
 }
 for(const name of scopes.keys())expand(name);
 for(const [a,b,text] of edits.sort((a,b)=>b[0]-a[0]))src=src.slice(0,a)+text+src.slice(b);
 return src;
};
