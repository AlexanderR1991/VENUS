"""Exercise the actual GTDR decoder, terrain renderer and profile at the Pages path."""
from playwright.sync_api import expect


def verify(p, base, width, english):
    locale = 'en' if english else 'de'
    assert p.goto(base+'radar-lab.html?lang='+locale+'&image=68c56e152c6399af').ok
    view = p.locator('#surface')
    expect(view).to_have_attribute('data-image', '68c56e152c6399af', timeout=30000)
    assert p.locator('#views option').count() >= 550
    expect(p.locator('#peer')).to_be_disabled()
    assert '708 / 708' in p.locator('#gaps').inner_text()
    assert p.locator('#relief').inner_text() == ('2,587 m' if english else '2.587 m')
    assert p.evaluate('document.documentElement.scrollWidth') <= width
    p.wait_for_function("""() => {
        const c = document.querySelector('#surface');
        return c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data[3] > 0;
    }""")
    view.press('ArrowDown')
    p.locator('#foot').select_option('20')
    expect(p.locator('#heightScale')).to_contain_text('Ø 20 km')
    p.locator('#true').click()
    expect(p.locator('#ex')).to_have_value('1')
    p.locator('#top').click()
    expect(p.locator('#viewAngle')).to_contain_text('90°')
    p.locator('#cut').fill('720')
    p.locator('#cursor').fill('350')
    expect(p.locator('#distance')).to_contain_text('40.3' if english else '40,3')
    p.locator('[data-place="LADA-7"]').click()
    expect(view).to_have_attribute('data-image', 'ac59102a5c270979', timeout=30000)
    expect(p.locator('#relief')).to_have_text('80 m')
    expect(p.locator('[data-mode="transfer"]')).to_be_disabled()
    p.locator('[data-place="V187-301"]').click()
    expect(view).to_have_attribute('data-image', '9f364d0c9b27c922', timeout=30000)
    expect(p.locator('#distance')).to_contain_text('61.2' if english else '61,2')
    expect(p.locator('#distance')).to_contain_text('25.2' if english else '25,2')
    p.locator('[data-mode="transfer"]').click()
    expect(p.locator('#interpretation')).to_contain_text('Reversed 2' if english else 'Umgekehrt 2')
    p.locator('#peer').click()
    expect(view).to_have_attribute('data-image', 'a34a1c9225e02909')
    expect(p.locator('[data-mode="transfer"]')).to_have_attribute('aria-pressed', 'true')
    assert 'image=a34a1c9225e02909' in p.locator('#gallery').get_attribute('href')
    p.locator('#views').select_option('2f9729e4f1d1bd14')
    expect(view).to_have_attribute('data-image', '2f9729e4f1d1bd14', timeout=30000)
    expect(p.locator('#value')).to_have_text('Data gap' if english else 'Messlücke')
    assert p.evaluate('document.documentElement.scrollWidth') <= width
    print('RADAR LAB', width, locale, '3D, profile, height range, opposite look and gap verified')
