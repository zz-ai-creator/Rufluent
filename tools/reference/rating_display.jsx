import React from 'react'
import {createRoot} from 'react-dom/client'
import {RatingDisplay,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.rows=[
  {value:3.5}, {value:0,count:0,size:'small'}, {value:1.24,count:25,color:'brand'},
  {value:1.25,count:1234,color:'marigold',size:'large'},
  {value:4.75,count:1234567,size:'extra-large'},
  {value:2.5,compact:true,count:18,color:'brand'},
  {value:3,max:3,'aria-label':'Three stars'},
  {value:5.5,max:7,color:'marigold',size:'extra-large'}
]
function Page(){
  const [index,next]=React.useReducer(i=>(i+1)%window.rows.length,0)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:24}}>
      <Button onClick={next}>Next</Button>
      <RatingDisplay {...window.rows[index]}/>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
