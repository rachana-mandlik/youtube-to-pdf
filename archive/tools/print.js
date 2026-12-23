async source => {
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',flowchart:{rankSpacing:22,padding:7},
    themeVariables:{fontFamily:'Arial',primaryColor:'#e1f4ef',primaryTextColor:'#143746',
      primaryBorderColor:'#50928f',lineColor:'#216969',xyChart:{plotColorPalette:'#127a78'}}})
  document.body.innerHTML=marked.parse(source,{gfm:true})
  document.title=(document.querySelector('h1')?.textContent || 'Study notes')+' - Summary'
  let id=0
  for(const block of document.querySelectorAll('pre code.language-mermaid')){
    let svg
    try{
      const source=block.textContent.trim()
      await mermaid.parse(source)
      svg=(await mermaid.render('study'+id++,source)).svg
    }catch{
      const fallback=document.createElement('p')
      const nodes=Array.from(block.textContent.matchAll(/\["([^"]+)"\]/g),m=>m[1])
      fallback.textContent=nodes.length?nodes.join(' → '):'Chart unavailable. See the accompanying text.'
      block.parentNode.replaceWith(fallback)
      continue
    }
    const figure=document.createElement('figure')
    figure.innerHTML=svg
    block.parentNode.replaceWith(figure)
  }
  for(const heading of document.querySelectorAll('h3')){
    if(!/^\d+\./.test(heading.textContent)) continue
    const section=document.createElement('section')
    heading.before(section)
    section.append(heading)
    while(section.nextElementSibling?.matches('p,blockquote,ul')) {
      section.append(section.nextElementSibling)
    }
  }
  for(const figure of document.querySelectorAll('figure')){
    const caption=figure.previousElementSibling
    if(caption?.tagName==='SECTION' && caption.lastElementChild?.textContent.includes('How the steps fit')){
      figure.prepend(caption.lastElementChild)
    }
  }
  const first=document.querySelector('figure')
  const second=first?.nextElementSibling
  if(second?.matches('figure')){
    const timeline=document.createElement('div')
    timeline.className='timeline'
    first.before(timeline)
    timeline.append(first,second)
  }
  await document.fonts.ready
}
