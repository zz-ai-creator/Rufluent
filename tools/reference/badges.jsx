import React from 'react'
import {createRoot} from 'react-dom/client'
import {Badge,CounterBadge,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors=['brand','danger','important','informative','severe','subtle','success','warning']
const groups=['filled','outline','tint','ghost'].map((appearance,i)=>
  colors.map((color,j)=>({appearance,color,children:'B'+(i*8+j+1)})))
for(const shape of ['circular','rounded','square']){
  groups.push(['tiny','extra-small','small','medium','large','extra-large'].map((size,j)=>({
    size,shape,children:j<2?null:'S'+groups.length+j
  })))
}
groups.push([{children:'Default'}])
const icon=<span aria-hidden="true" style={{display:'block',width:'1em',height:'1em',background:'currentColor'}}/>
for(const size of ['small','medium','large','extra-large']){
  const row=groups.length
  groups.push([
    {size,icon,children:'L'+row},
    {size,icon,iconPosition:'after',children:'R'+row},
    {size,icon},
    {size,icon,children:'N'+row}
  ])
}
createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16,gap:16}}>
    {groups.map((group,i)=><div key={i} style={{display:'flex',alignItems:'center',gap:16}}>
      {group.map((props,j)=><Badge key={j} {...props}/>)}
    </div>)}
    <div style={{display:'flex',alignItems:'center',gap:16}}>
      <CounterBadge/><CounterBadge count={17}/><CounterBadge count={99}/><CounterBadge count={100}/>
      <CounterBadge count={22} overflowCount={9} color="danger"/>
      <CounterBadge count={-3} appearance="outline"/><CounterBadge dot count={20}/>
      <CounterBadge count={77}>New</CounterBadge><CounterBadge showZero size="large"/>
    </div>
  </FluentProvider>)
