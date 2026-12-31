import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Tag,TagPicker,TagPickerButton,TagPickerControl,TagPickerGroup,
  TagPickerInput,TagPickerList,TagPickerOption,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const custom={spacingHorizontalXXS:'5px',spacingHorizontalXS:'7px',spacingHorizontalSNudge:'9px',
  spacingHorizontalMNudge:'14px',spacingHorizontalS:'12px',spacingHorizontalM:'18px',
  spacingVerticalSNudge:'9px',spacingVerticalS:'11px',spacingVerticalMNudge:'15px',spacingVerticalM:'17px'}
const compact={spacingVerticalSNudge:'3px',spacingVerticalMNudge:'5px',spacingVerticalM:'7px'}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%6,0)
  const base=window.dark?webDarkTheme:webLightTheme
  const theme=[1,2].includes(step)?{...base,...custom}:step>=4?{...base,...compact}:base
  return <FluentProvider theme={theme} dir={[2,3,5].includes(step)?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <div style={{display:'flex',gap:12}}>
      {['medium','large','extra-large'].map(size=><div key={size} style={{display:'flex',flexDirection:'column',gap:16,width:308}}>
        {['outline','underline','filled-lighter'].map((appearance,index)=>{
          const name=size+' '+appearance
          const values=index===2?['Ada','Ben']:[]
          return <TagPicker key={name} size={size} appearance={appearance} selectedOptions={values}>
            <TagPickerControl>
              <TagPickerGroup aria-label={'Chosen '+name}>
                {values.map(v=><Tag key={v} value={v} dismissible>{v}</Tag>)}
              </TagPickerGroup>
              {index===1?<TagPickerButton aria-label={name} placeholder={'Pick '+name}/>:
                <TagPickerInput aria-label={name} placeholder="Add people"/>}
            </TagPickerControl>
            <TagPickerList><TagPickerOption value="Cleo">Cleo</TagPickerOption></TagPickerList>
          </TagPicker>
        })}
      </div>)}
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
