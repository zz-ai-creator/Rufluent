import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,RatingItem,RatingItemProvider} from '@fluentui/react-components'
import {StarFilled,StarRegular} from '@fluentui/react-icons'

function Page(){
  const [compact,toggle]=React.useReducer(v=>!v,false)
  const shared={iconFilled:StarFilled,iconOutline:StarRegular}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Change mode</Button>
      <div id="display" style={{display:'flex'}}>
        <RatingItemProvider value={{...shared,interactive:false,value:1.5,compact,size:compact?'small':'large',color:'marigold',step:1}}>
          {[1,2,3].map(value=><RatingItem key={value} value={value}/>)}
        </RatingItemProvider>
      </div>
      <div id="edit" style={{display:'flex'}}>
        <RatingItemProvider value={{...shared,interactive:true,value:compact?2:1.5,name:'score',size:compact?'medium':'extra-large',color:'brand',step:compact?1:0.5}}>
          {[1,2,3].map(value=><RatingItem key={value} value={value}/>)}
        </RatingItemProvider>
      </div>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
