"""10.12.2026: buildozer берёт самую новую build-tools, а Google выложил пробную 38.0.0rc1,
которую sdkmanager не скачивает -> сборка падает. Правим buildozer внутри контейнера сборки:
пробные (rc) версии не выбирать. Если строка не найдена — ничего не трогаем."""
import buildozer.targets.android as m
p = m.__file__
s = open(p, encoding='utf-8').read()
old = "latest_v_build_tools = sorted(available_v_build_tools)[-1]"
new = "latest_v_build_tools = sorted(v for v in available_v_build_tools if not v.is_prerelease)[-1]"
if old in s:
    open(p, 'w', encoding='utf-8').write(s.replace(old, new))
    print('bz_skip_rc: patched', p)
else:
    print('bz_skip_rc: line not found, skipped', p)
