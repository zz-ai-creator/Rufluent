import React from 'react'
import {createRoot} from 'react-dom/client'
import {PresenceBadge,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
const sizes=['tiny','extra-small','small','medium','large','extra-large']
const statuses=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown']
const rows=window.rows=[false,true].flatMap(outOfOffice=>statuses.flatMap(status=>
  sizes.map(size=>({status,outOfOffice,size}))))
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <div style={{background:window.scheme==='dark'?'#424242':'#e0e0e0',display:'grid',gridTemplateColumns:'repeat(6,48px)'}}>
      {rows.map((props,index)=><div key={index} style={{height:48,display:'grid',placeItems:'center'}}><PresenceBadge {...props}/></div>)}
    </div>
  </FluentProvider>
)
