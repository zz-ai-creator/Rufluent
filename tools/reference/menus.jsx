import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Menu,MenuTrigger,MenuButton,MenuPopover,MenuList,MenuItem,MenuItemLink,MenuDivider,MenuGroup,MenuGroupHeader,MenuSplitGroup,Button,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const symbol=<svg width="20" height="20" viewBox="0 0 20 20"><path fill="currentColor" d="M3 8H8V3H12V8H17V12H12V17H8V12H3Z"/></svg>
const details=window.details?{
  Copy:{icon:symbol,subText:'To clipboard',secondaryContent:'Ctrl+C'},
  Paste:{icon:symbol,subText:'Unavailable',secondaryContent:'Ctrl+V'},
  Delete:{secondaryContent:'Del'},
  Rename:{icon:symbol,secondaryContent:'F2'}
}:window.multiline?{Delete:{subText:'Move to trash','aria-label':'Delete'}}:{}
function Section({title,children}){
  if(window.split&&title==="Organize")return <MenuSplitGroup aria-label="Edit actions">{children}</MenuSplitGroup>
  return window.groups?<MenuGroup><MenuGroupHeader>{title}</MenuGroupHeader>{children}</MenuGroup>:children
}
function Command({children,onClick,...props}){
  if(!window.links)return <MenuItem {...props} onClick={onClick}>{children}</MenuItem>
  return <MenuItemLink {...props} href={'#'+children.toLowerCase()} onClick={event=>{
    if(children==='Rename')event.preventDefault()
    onClick(event)
  }}>{children}</MenuItemLink>
}
function Sample(){
  const [keep,setKeep]=React.useState(false)
  if(window.itemNames)return <FluentProvider theme={webLightTheme}>
    <MenuList aria-label="Edit">
      <MenuItem icon={symbol} subText="To clipboard" secondaryContent="Ctrl+C">Copy</MenuItem>
      <MenuItem icon="X">Remove</MenuItem>
      <MenuItem icon={<span aria-hidden="true">+</span>}>Add</MenuItem>
      <MenuItem aria-label="Rename" secondaryContent="F2">Edit</MenuItem>
    </MenuList>
  </FluentProvider>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{display:'flex',gap:100,padding:32,height:'100vh',boxSizing:'border-box',alignItems:'flex-start'}}>
    <Menu persistOnItemClick={window.persist?keep:undefined} hasIcons={window.details} hasCheckmarks={window.details?false:undefined}>
      <MenuTrigger disableButtonEnhancement><MenuButton>Actions</MenuButton></MenuTrigger>
      <MenuPopover>
        <MenuList aria-label="Commands" hasCheckmarks={window.details}>
          <Section title="Clipboard">
            <Command aria-label={window.details?"Copy":undefined} {...details.Copy} persistOnClick={window.persist||undefined} onClick={()=>window.events.push('C')}>Copy</Command>
            <Command aria-label={window.details?"Paste":undefined} {...details.Paste} disabled onClick={()=>window.events.push('P')}>Paste</Command>
            {window.search && <MenuItem aria-label="Duplicate" onClick={()=>window.events.push('L')}>Clone</MenuItem>}
            {window.nested && <Menu>
              <MenuTrigger disableButtonEnhancement><MenuItem>Share</MenuItem></MenuTrigger>
              <MenuPopover><MenuList aria-label="Share options">
                <MenuItem onClick={()=>window.events.push('M')}>Mail</MenuItem>
                <MenuItem onClick={()=>window.events.push('L')}>Link</MenuItem>
              </MenuList></MenuPopover>
            </Menu>}
          </Section>
          <MenuDivider/>
          <Section title="Organize">
            <Command aria-label={window.details?"Delete":undefined} {...details.Delete} persistOnClick={window.persist?false:undefined} onClick={()=>window.events.push('D')}>Delete</Command>
            <Command aria-label={window.details?"Rename":undefined} {...details.Rename} onClick={()=>window.events.push('R')}>Rename</Command>
          </Section>
        </MenuList>
      </MenuPopover>
    </Menu>
    <Button onClick={()=>{window.events.push('A');if(window.persist)setKeep(!keep)}}>After</Button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
