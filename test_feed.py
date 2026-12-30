import httpx
import asyncio
async def get():
    r = await httpx.AsyncClient().get('https://nfs.faireconomy.media/ff_calendar_thisweek.json')
    print(r.status_code)
    print(r.text[:200])
asyncio.run(get())
