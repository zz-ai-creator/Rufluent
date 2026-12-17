import {Priority} from './priority.jsx';
import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Button,Input,Switch,Checkbox,Dropdown,Option,Slider,ProgressBar,Menu,MenuTrigger,MenuButton,MenuList,MenuItem,MenuPopover,TabList,Tab,Accordion,AccordionItem,AccordionHeader,AccordionPanel,Tooltip,Dialog,DialogSurface,DialogBody,DialogTitle,DialogContent,DialogActions,DialogTrigger,Radio,RadioGroup,SpinButton,MessageBar,MessageBarBody,Spinner,Label} from '@fluentui/react-components';
import {AddRegular} from '@fluentui/react-icons';
const styles='#live .row[data-control="14"]:has([aria-expanded="true"]){height:auto;min-height:48px;align-items:flex-start}.page{min-height:100vh;box-sizing:border-box;padding:28px max(20px,calc((100vw - 1100px)/2));background:var(--colorNeutralBackground2)} .top,.tools{display:flex;align-items:center;gap:16px;flex-wrap:wrap}.top{justify-content:space-between}.page h1{font-size:24px;line-height:32px;margin:4px 0}.kicker{font-size:12px;font-weight:600;letter-spacing:1.5px;color:var(--colorBrandForeground1)}.info{font-size:13px;color:var(--colorNeutralForeground2);margin:8px 0 20px}.scroll{overflow:auto;border:1px solid var(--colorNeutralStroke2);border-radius:10px}.matrix{background:var(--colorNeutralBackground1);display:grid;grid-template-columns:minmax(150px,1fr) repeat(3,288px);min-width:1014px}.head{padding:12px 16px;font-weight:600;border-bottom:1px solid var(--colorNeutralStroke2)}.row{height:48px;display:flex;align-items:center;padding:0 16px;box-sizing:border-box}.name{font-size:13px;color:var(--colorNeutralForeground2)}.matrix img{display:block}.col{position:relative}.col:after{content:"";pointer-events:none;position:absolute;inset:0;border-left:1px solid var(--colorNeutralStroke2);background:repeating-linear-gradient(transparent 0 47px,var(--colorNeutralStroke2) 47px 48px)}.more{background:var(--colorNeutralBackground1);border-radius:8px;padding:20px;margin-top:18px}.more h2{font-size:16px;margin:0 0 16px}.more .tools{margin-bottom:16px}';
const labels=['Primary button','Secondary button','Icon button','Text input','Input error','Dropdown','Switch · On','Switch · Off','Checkbox · Checked','Checkbox · Unchecked','Slider','Progress bar','Menu button','Tabs','Accordion header'];
function Controls({size,disabled}){
 const p={size,disabled},full={width:256,minWidth:0},w={width:112},[tab,setTab]=useState('design');
 const rows=[
 <Button {...p} appearance="primary" style={w}>Apply</Button>,<Button {...p} style={w}>Cancel</Button>,
 <Tooltip content="Add" relationship="label"><Button {...p} appearance="subtle" icon={<AddRegular/>} aria-label="Add"/></Tooltip>,
 <Input {...p} style={full} defaultValue="Studio" aria-label="Name"/>,<Input {...p} style={full} aria-invalid="true" placeholder="Enter a name" aria-label="Name"/>,
 <Dropdown {...p} style={full} aria-label="Format" defaultValue="Wide" defaultSelectedOptions={['Wide']}><Option>Wide</Option><Option>Fit</Option></Dropdown>,
 <Switch disabled={disabled} defaultChecked label="Preview"/>,<Switch disabled={disabled} label="Preview"/>,
 <Checkbox disabled={disabled} defaultChecked label="Snap"/>,<Checkbox disabled={disabled} label="Snap"/>,
 <Slider style={full} size={size==='small'?'small':'medium'} disabled={disabled} aria-label="Level" defaultValue={65}/>,
 <ProgressBar style={full} value={0.65} thickness="large" aria-label="Loading"/>,
 <Menu><MenuTrigger disableButtonEnhancement><MenuButton {...p} style={{width:120}}>Options</MenuButton></MenuTrigger><MenuPopover><MenuList><MenuItem>Copy</MenuItem><MenuItem>Pin</MenuItem></MenuList></MenuPopover></Menu>,
 <TabList {...p} selectedValue={tab} onTabSelect={(_,d)=>setTab(d.value)}><Tab value="design">Design</Tab><Tab value="code">Code</Tab></TabList>,
 <Accordion collapsible style={full}><AccordionItem disabled={disabled} value="properties"><AccordionHeader size={size}>Properties</AccordionHeader><AccordionPanel>Studio</AccordionPanel></AccordionItem></Accordion>];
 return rows.map((r,i)=><div className="row" data-control={i} key={i}>{r}</div>)
}
function usePreviewScale(){
 const [ratio,setRatio]=useState(window.devicePixelRatio);
 React.useEffect(()=>{
   const query=matchMedia('(resolution: '+ratio+'dppx)');
   const refresh=()=>setRatio(window.devicePixelRatio);
   query.addEventListener('change',refresh);
   return ()=>query.removeEventListener('change',refresh);
 },[ratio]);
 const scale=[100,125,150,175,200].reduce((a,b)=>Math.abs(b-ratio*100)<=Math.abs(a-ratio*100)?b:a);
 return {scale,exact:Math.abs(scale-ratio*100)<0.001};
}
function Page(){
 const {scale,exact}=usePreviewScale();
 const [dark,setDark]=useState(false),[off,setOff]=useState(false),[d,setD]=useState(1),[epoch,reset]=useState(0);
 const size=['small','medium','large'][d],key=[+dark,+off,d].join('-'),theme=dark?webDarkTheme:webLightTheme;
 const pair=captures[key]||[];
 return <FluentProvider theme={theme}><style>{styles}</style><main className="page">
 <div className="top"><div><div className="kicker">RUFLUENT UI  /  FLUENT REACT 9.75.0</div><h1>Component comparison</h1></div>
 <div className="tools"><TabList selectedValue={d} onTabSelect={(_,s)=>setD(s.value)}>{['Small','Medium','Large'].map((n,i)=><Tab key={i} value={i}>{n}</Tab>)}</TabList>
 <Switch label="Dark" checked={dark} onChange={(_,s)=>setDark(s.checked)}/><Switch label="Disabled" checked={off} onChange={(_,s)=>setOff(s.checked)}/><Button onClick={()=>reset(epoch+1)}>Reset</Button></div></div>
 <div className="info">React column is interactive. Add screenshots for side-by-side comparison. Recommended browser zoom 100%.</div>
 <div className="scroll"><section className="matrix">
 {['Control','Fluent React · Live','Before · 1× Archive','After · Native '+scale+'%'].slice(0,2+pair.length).map(h=><div key={h} className="head">{h}</div>)}
 <div>{labels.map(l=><div className="row name" key={l}>{l}</div>)}</div>
 <div className="col" id="live"><Controls key={key+epoch} size={size} disabled={off}/></div>
 {pair.map((src,i)=><div className="col" key={i}><img style={{imageRendering:i && exact?"pixelated":"auto"}} src={i ? captures[key+"-"+scale] : src} width="288" height="720" alt={i?'Slint After':'Slint Before'}/></div>)}
 </section></div>
 <section className="more"><h2>React More examples</h2><div className="tools">
 {['primary','secondary','outline','subtle','transparent'].map(a=><Button key={a} appearance={a} disabled={off} size={size}>{a}</Button>)}
 <Dialog><DialogTrigger disableButtonEnhancement><Button disabled={off}>Open dialog</Button></DialogTrigger><DialogSurface><DialogBody><DialogTitle>Save changes？</DialogTitle><DialogContent>Save the current settings before closing.</DialogContent><DialogActions><DialogTrigger disableButtonEnhancement><Button appearance="primary">Save</Button></DialogTrigger><DialogTrigger disableButtonEnhancement><Button>Cancel</Button></DialogTrigger></DialogActions></DialogBody></DialogSurface></Dialog>
 <Tooltip content="Hover or focus with the keyboard to show a tooltip" relationship="description"><Button disabled={off}>Tooltip</Button></Tooltip></div>
 <div className="tools"><RadioGroup disabled={off} layout="horizontal" defaultValue="a"><Radio value="a" label="Local"/><Radio value="b" label="Recent"/></RadioGroup><SpinButton disabled={off} defaultValue={72} min={0} max={100} aria-label="Opacity"/><Spinner size="tiny" label="Loading"/></div>
 <MessageBar intent="info"><MessageBarBody>Switch and Checkbox use the React default sizes. The progress bar is 4 px high. Controls share the container width.</MessageBarBody></MessageBar>
 </section><Priority key={epoch} dark={dark} scale={scale} exact={exact}/></main></FluentProvider>
}
createRoot(document.getElementById('root')).render(<Page/>);
