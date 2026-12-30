import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Breadcrumb,BreadcrumbItem,BreadcrumbButton,BreadcrumbDivider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const rows=[["Home","Files","Notes"],["Start","Folder","Article"],["Root","Locked","Report"]]
function Trails(){
  const [history,setHistory]=React.useState('')
  function visit(index){window.events.push(index);setHistory(value=>value+index)}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} dir={window.rtl?"rtl":"ltr"}
      style={{display:'flex',flexDirection:'column',gap:8,padding:16,height:180,boxSizing:'border-box'}}>
    {rows.map((row,i)=><Breadcrumb key={i} size={['small','medium','large'][i]} aria-label={['Path','Location','History'][i]}>
      {row.map((name,j)=><React.Fragment key={name}>
        {j>0 && <BreadcrumbDivider/>}
        <BreadcrumbItem><BreadcrumbButton icon={window.mixed && j===0?<svg width="1em" height="1em" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path d="M4 4H16V16H4Z"/></svg>:undefined}
          href={window.links||(window.mixed&&j===0)?"#"+name:undefined} current={j===2} disabled={name==='Locked'} onClick={event=>{event.preventDefault();visit(i*3+j)}}>{name}</BreadcrumbButton></BreadcrumbItem>
      </React.Fragment>)}
    </Breadcrumb>)}
    <span>Visited {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Trails/>)
