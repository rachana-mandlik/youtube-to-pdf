// Scriptable: save as Transcript. Only the title, link and captions go to the PDF service.
async function request(url, body, pdf=false) {
  const r = new Request(url)
  r.timeoutInterval = pdf ? 120 : 30
  r.headers = {"Accept-Language":"en-US,en;q=0.9","Content-Type":"application/json"}
  if (body) {
    r.method = "POST"
    r.body = JSON.stringify(body)
  }
  const data = pdf ? await r.load() : await r.loadString()
  if (r.response.statusCode !== 200 || (pdf && !data.toBase64String().startsWith("JVBERi0"))) {
    throw Error((pdf ? "PDF service" : "YouTube") + " returned " + r.response.statusCode + ". Please try again later.")
  }
  return data
}

async function transcript(id) {
  if (!/^[\w-]{11}$/.test(id)) throw Error("Open Transcript PDF from the YouTube to PDF page.")
  const url = "https://www.youtube.com/watch?v=" + id
  const page = await request(url)
  const key = page.match(/"INNERTUBE_API_KEY":\s*"([\w-]+)"/)
  if (!key) throw Error("YouTube did not provide video information on this connection.")
  const player = JSON.parse(await request("https://www.youtube.com/youtubei/v1/player?key=" + key[1], {
    context:{client:{clientName:"ANDROID",clientVersion:"20.10.38"}}, videoId:id
  }))
  const info = player.captions?.playerCaptionsTracklistRenderer
  const tracks = (info?.captionTracks || []).sort((a,b)=>Number(a.kind==="asr")-Number(b.kind==="asr"))
  const english = t => /^en(-|$)/i.test(t.languageCode)
  const choices = tracks.filter(english)
  if (info?.translationLanguages?.some(l=>l.languageCode==="en")) {
    choices.push(...tracks.filter(t=>!english(t) && t.isTranslatable))
  }
  for (const track of choices) {
    if (!/^https:\/\/(?:[\w-]+\.)*youtube\.com\/api\/timedtext\?/.test(track.baseUrl)) continue
    const xml = await request(track.baseUrl.replace("&fmt=srv3","") + (english(track) ? "" : "&tlang=en"))
    if (xml.includes("<text ")) return {url,title:player.videoDetails.title,xml}
  }
  throw Error("No accessible English captions or English translation for this video.")
}

async function main() {
  const item = await transcript(args.queryParameters.video || "")
  const data = await request("https://youtube-to-pdf-lbdu.onrender.com/pdf", item, true)
  const name = Array.from(item.title.replace(/[\\/:*?"<>|\x00-\x1f]/g,"-")).slice(0,100).join("")
  await DocumentPicker.exportData(data, name + ".pdf")
}
try { await main() }
catch (error) {
  const alert = new Alert()
  alert.title = "Transcript PDF"
  alert.message = error.message
  alert.addAction("OK")
  await alert.presentAlert()
}
Script.complete()
