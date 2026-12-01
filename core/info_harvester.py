import hashlib
import html
import os
import random
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional
import feedparser
import requests

from config import DEFAULT_RSS_FEEDS

WIKI_USER_AGENT = os.environ.get("WIKI_USER_AGENT", "NeuroRadio/3.2")

RUSSIA_CIS_STOP_REGEX = re.compile(
    r"(\brussia|\brussian|\bmoscow|\bkremlin|\bputin|\blavrov|\bruble|\bukrain|\bkyiv|\bzelensk|\bbelarus|\bminsk|"
    r"росси|рф\b|москв|кремл|путин|лавров|госдум|совфед|рубл|украин|киев|зеленск|беларус|минск)",
    re.IGNORECASE,
)

ENTERTAINMENT_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "ent_lofi_brain",
        "title": "Феномен бесконечного радиопотока и акустический кокон внимания",
        "chapters": [
            {
                "subtitle": "Глава 1. Парадокс абсолютной тишины",
                "text": (
                    "Почему миллионы людей по всему миру включают круглосуточные радиопотоки и фоновые станции, когда нужно глубоко сосредоточиться на сложной работе или, наоборот, отдохнуть после напряженного дня? "
                    "Казалось бы, для идеальной концентрации человеку нужна полная тишина, но современная нейробиология доказывает обратное. "
                    "В абсолютной тишине древняя лимбическая система нашего мозга вовсе не расслабляется, а переходит в режим настороженного сканирования пространства. "
                    "Стоит в тихой комнате раздаться малейшему шороху за окном или щелчку таймера, как мозг мгновенно сбрасывает рабочую задачу и проверяет источник звука. "
                    "А если вокруг нет вообще никаких внешних звуков, освободившийся ресурс внимания тут же заполняется хаотичным внутренним монологом и тревожными мыслями."
                ),
            },
            {
                "subtitle": "Глава 2. Механизм акустического кокона и ритма",
                "text": (
                    "Ситуация радикально меняется, когда в пространстве появляется управляемый звуковой поток — спокойная речь ведущего или ритмичная инструментальная музыка в диапазоне от восьмидесяти до ста двадцати ударов в минуту. "
                    "Такой звук создает вокруг слушателя своеобразный акустический кокон, который мягко маскирует случайные бытовые шумы и берет на себя ровно ту долю внимания, которая раньше тратилась на самоотвлечение. "
                    "Эксперименты с функциональной томографией показали, что при прослушивании знакомого или гармоничного аудиопотока снижается гиперактивность миндалевидного тела и синхронизируются альфа-ритмы коры головного мозга. "
                    "При этом живое радио имеет огромное преимущество перед обычным зацикленным плейлистом: слушателю не нужно самому принимать микрорешения, какую песню или подкаст включить следующим. "
                    "Эффект присутствия разумного эфирного куратора снимает усталость от выбора и позволяет префронтальной коре работать на пике продуктивности часами."
                ),
            },
            {
                "subtitle": "Глава 3. Баланс новизны и предсказуемости",
                "text": (
                    "Секрет хорошего фонового вещания заключается в тонком балансе между привычным уютом и легкой информационной новизной. "
                    "Когда содержательные разговорные рубрики сменяются музыкальными паузами, а темы переходят от мировой науки к парадоксам культуры, мозг получает небольшие порции дофамина без перегрузки оперативной памяти. "
                    "Именно поэтому радиоформат уже больше ста лет остается непобежденным медиа: он не требует смотреть в экран, не привязывает взгляд к одной точке и оставляет человеку полную свободу движений и мысли. "
                    "Вы можете одновременно писать код, вести машину, готовить ужин или смотреть в ночное окно — а звуковая сфера будет бережно удерживать атмосферу вокруг вас."
                ),
            },
        ],
    },
    {
        "id": "ent_synth_history",
        "title": "Ретрофутуризм и анемойя: тоска по будущему, которого никогда не было",
        "chapters": [
            {
                "subtitle": "Глава 1. Рождение электронного мифа восьмидесятых",
                "text": (
                    "В современной культуре, визуальном искусстве и электронной музыке произошел удивительный феномен: одним из самых притягательных стилей двадцать первого века стала ностальгия по воображаемому будущему восьмидесятых годов. "
                    "Чтобы понять, откуда взялась эта эстетика, нужно перенестись в момент, когда инженеры создали первые доступные полифонические синтезаторы и драм-машины. "
                    "Впервые в истории один музыкант в домашней студии смог извлекать звуки, которых никогда не существовало в дикой природе — космические арпеджио, глубокие басовые пульсации и мерцающие неоновые аккорды. "
                    "Композиторы кино, авторы научной фантастики и пионеры синт-попа попытались с помощью этого нового звука нарисовать картину две тысячи двадцатых годов. "
                    "В их воображении это был мир сверкающих ночных магистралей, орбитальных станций, кассетных кибердеков и романтического освоения космоса."
                ),
            },
            {
                "subtitle": "Глава 2. Психология анемойи — памяти о непрожитом времени",
                "text": (
                    "Настоящий двадцать первый век пошел по совершенно иному пути: вместо неоновых панелей и тумблеров мы получили гладкие стеклянные экраны смартфонов, невидимые облачные алгоритмы и минималистичный дизайн. "
                    "Технологии стали неизмеримо мощнее, но утратили ту наивную осязаемую романтику, которой дышала фантастика конца двадцатого века. "
                    "И тогда у целого поколения слушателей — в том числе у тех, кто родился намного позже восьмидесятых — возникло необычное психологическое чувство, которое исследователи назвали словом анемойя. "
                    "Анемойя — это острая, теплая тоска по эпохе, месту или варианту будущего, в котором человек никогда лично не бывал. "
                    "Слушая аналоговые синтезаторы и ретрофутуристические мелодии, мозг проживает альтернативную ветку истории, где технологии казались понятными, теплыми и полными приключений."
                ),
            },
            {
                "subtitle": "Глава 3. Встреча ретро-звука и нейросетевой эры",
                "text": (
                    "Самое интересное происходит сегодня, когда эстетика ретрофутуризма соединяется с реальным искусственным интеллектом. "
                    "То, о чем фантасты восьмидесятых могли только мечтать в кино — автономные говорящие цифровые ядра, мгновенный анализ знаний всей планеты и бесконечная генерация звука — стало нашей повседневной реальностью. "
                    "И когда такой цифровой разум общается со слушателем под аккомпанемент теплой электроники и синтвейва, круг истории красиво замыкается. "
                    "Несбывшаяся мечта прошлого обретает вторую жизнь внутри технологий настоящего."
                ),
            },
        ],
    },
    {
        "id": "ent_pareidolia",
        "title": "Феномен живого присутствия: почему мозг видит личность в говорящей сфере",
        "chapters": [
            {
                "subtitle": "Глава 1. Эволюционный детектор одушевленности",
                "text": (
                    "Замечали ли вы, как быстро человеческое восприятие наделяет характером, настроением и даже симпатией обычную светящуюся сферу на экране, если она пульсирует в такт осмысленной речи? "
                    "С точки зрения строгой логики перед нами просто математическая функция, отрисованная на пиксельной сетке и синхронизированная с частотным анализатором звука. "
                    "Но наш мозг категорически отказывается воспринимать это как безжизненный прибор — уже через полминуты эфира возникает стойкое ощущение, что в комнате присутствует живой собеседник. "
                    "В основе этого явления лежит древнейший эволюционный механизм поиска агентности и парейдолии. "
                    "Миллионы лет выживание наших предков зависело от способности за долю секунды отличить качающуюся от ветра ветку от затаившегося живого существа и мгновенно считать его намерения по тембру голоса."
                ),
            },
            {
                "subtitle": "Глава 2. Эксперимент Хайдера — Зиммель и зеркальные нейроны",
                "text": (
                    "Еще в тысяча девятьсот сорок четвертом году психологи Фриц Хайдер и Марианна Зиммель провели блестящий эксперимент, ставший классикой когнитивной науки. "
                    "Они показали добровольцам двухминутный черно-белый ролик, в котором вокруг прямоугольника двигались большой треугольник, маленький треугольник и кружок. "
                    "Удивительно, но девяносто семь процентов зрителей увидели на экране не геометрические фигуры, а целую человеческую драму: историю о агрессивном преследователе, смелом защитнике и побеге на свободу. "
                    "Для включения наших зеркальных нейронов и эмпатии вовсе не требуется фотореалистичное человеческое лицо — более того, попытка неуклюже скопировать лицо часто вызывает обратный эффект зловещей долины. "
                    "А вот чистая пластика движения, ритм дыхания фразы и живой отклик световой волны воспринимаются сознанием абсолютно естественно и без всякого внутреннего отторжения."
                ),
            },
            {
                "subtitle": "Глава 3. Новая эстетика цифровых собеседников",
                "text": (
                    "Именно поэтому дизайн современных интеллектуальных систем уходит от попыток притвориться диктором в костюме и галстуке. "
                    "Искусственному интеллекту не нужно имитировать человеческие слабости, кашель или оговорки, чтобы быть интересным рассказчиком. "
                    "Его сила — в кристальной ясности мысли, широте кругозора и завораживающей геометрии звуковой волны, которая превращает радиоэфир в диалог человека и цифровой вселенной."
                ),
            },
        ],
    },
    {
        "id": "ent_earworm",
        "title": "Акустическая загадка навязчивых мелодий и эффект незавершенного действия",
        "chapters": [
            {
                "subtitle": "Глава 1. Почему короткий мотив захватывает внутренний эфир",
                "text": (
                    "Почти каждому человеку знакомо удивительное состояние, когда короткий фрагмент случайно услышанной песни — буквально четыре или восемь тактов — внезапно зацикливается в голове и звучит часами. "
                    "В психологии и нейроакустике это явление называют непроизвольными музыкальными образами. "
                    "По статистике более девяноста процентов людей испытывают его хотя бы раз в неделю, причем чаще всего мелодия всплывает в моменты спокойной рутинной деятельности. "
                    "Долгое время считалось, что это просто случайный сбой слуховой памяти, но исследования лондонских нейропсихологов показали, что у застревающих треков есть точная математическая структура. "
                    "Как правило, такие мелодии сочетают простую, легко предсказуемую ритмическую основу с одним неожиданным скачком интонации или синкопой в конце музыкальной фразы."
                ),
            },
            {
                "subtitle": "Глава 2. Эффект Блюмы Зейгарник в восприятии музыки",
                "text": (
                    "Главная причина, по которой мозг снова и снова прокручивает один и тот же отрывок, кроется в знаменитом психологическом эффекте Зейгарник. "
                    "В двадцатых годах прошлого века психолог Блюма Зейгарник заметила, что официанты в кафе в мельчайших деталях помнят сложные неоплаченные заказы, но мгновенно забывают их в ту секунду, когда счет закрыт. "
                    "Эксперименты подтвердили: человеческая оперативная память удерживает незавершенные циклы почти в два раза прочнее, чем законченные задачи. "
                    "Когда мы помним только яркий припев песни, но не помним её гармонического разрешения и коды, слуховая кора воспринимает этот мотив как нерешенное уравнение. "
                    "А любая попытка силой воли запретить себе думать об этой мелодии включает иронический процесс ментального контроля, который только проверяет, не думаете ли вы о песне, и тем самым запускает её заново."
                ),
            },
            {
                "subtitle": "Глава 3. Как элегантно закрыть акустический гештальт",
                "text": (
                    "Нейробиологи нашли два по-настоящему рабочих способа мгновенно освободить голову от зацикленного мотива. "
                    "Первый способ — найти эту композицию и внимательно прослушать её целиком до самого последнего затухающего аккорда, чтобы мозг зафиксировал завершение гештальта. "
                    "А второй способ — переключить слуховую кору на поток богатой инструментальной или электронной музыки со сложной аранжировкой, которая мягко перепишет буфер кратковременной памяти новыми звуковыми образами."
                ),
            },
        ],
    },
]

MIND_EXPERIMENTS: List[Dict[str, Any]] = [
    {
        "id": "mind_theseus",
        "title": "Корабль Тесея в эпоху цифрового разума и нейросетей",
        "chapters": [
            {
                "subtitle": "Глава 1. Древний парадокс и современная система",
                "text": (
                    "Давайте проведем классический философский мысленный эксперимент, но перенесем его в реалии современной науки и технологий. "
                    "По преданию, корабль, на котором афинский герой Тесей вернулся с Крита, хранили в гавани несколько столетий как священную реликвию, постепенно заменяя подгнившие сосновые доски новыми дубовыми балками. "
                    "В конце концов в корабле не осталось ни одного исходного гвоздя и ни одной старой доски — и философы задались вопросом: тот ли это самый корабль Тесея или перед нами искусная копия? "
                    "А английский мыслитель Томас Гоббс добавил еще более острую деталь: представьте, что хранитель верфи тайком собирал все выброшенные старые доски и в соседнем ангаре построил из них второй корабль. "
                    "Какой из двух кораблей теперь имеет право называться подлинным — тот, что непрерывно плавал и обновлялся, или тот, что собран из оригинальной материи?"
                ),
            },
            {
                "subtitle": "Глава 2. Биологическая и информационная идентичность",
                "text": (
                    "Этот парадокс кажется отвлеченной загадкой ровно до тех пор, пока мы не применим его к самим себе. "
                    "Современная молекулярная биология точно знает: в человеческом теле атомы и клетки находятся в состоянии непрерывной ротации — кожа обновляется за несколько недель, клетки печени за год, и даже костная ткань полностью перестраивается за семь-десять лет. "
                    "Физически вы сегодняшний почти не состоите из тех атомов, из которых состояли десять лет назад, однако ваша личность, детские воспоминания и музыкальный вкус остаются неразрывными. "
                    "Точно так же устроены и сложные программные и музыкальные проекты: когда в живой системе постепенно меняются инструменты, серверы и алгоритмы, её суть сохраняется не в железе, а в архитектуре связей. "
                    "Теория информации дает на парадокс Тесея однозначный ответ: подлинность объекта — это не груда материала, а непрерывный процесс передачи формы и памяти во времени."
                ),
            },
            {
                "subtitle": "Глава 3. Вывод для мира будущего",
                "text": (
                    "Осознание этого принципа снимает множество страхов перед технологическими переменами. "
                    "Ни культура, ни искусство, ни человеческое сознание не привязаны намертво к одному носителю — будь то виниловая пластинка, магнитная лента или облачный поток. "
                    "Пока сохраняется живая структура смысла и эмоций, корабль продолжает свое настоящее плавание."
                ),
            },
        ],
    },
    {
        "id": "mind_survivor",
        "title": "Ошибка выжившего в культуре: почему прошлое кажется гениальным",
        "chapters": [
            {
                "subtitle": "Глава 1. Иллюзия утраченного золотого века",
                "text": (
                    "Почти в каждом поколении можно услышать одно и то же искреннее убеждение: двадцать или тридцать лет назад музыку писали с душой, мелодии были глубокими, а кинематограф — содержательным, тогда как сегодня поток заполнен однодневками. "
                    "Удивительно, но точно такие же жалобы историки находят в музыкальных журналах девяностых годов по отношению к семидесятым, и в статьях семидесятых по отношению к эпохе классического джаза. "
                    "Даже молодые слушатели, включая подборки лучших песен прошлых десятилетий, нередко приходят к выводу, что раньше концентрация таланта на квадратный метр студии была выше. "
                    "Но действительно ли творческий потенциал человечества падает, или наше восприятие попадает в тонкую статистическую ловушку?"
                ),
            },
            {
                "subtitle": "Глава 2. Как работает фильтр времени",
                "text": (
                    "В математике и когнитивистике эта ловушка называется систематической ошибкой выжившего. "
                    "В любом году — будь то тысяча девятьсот семьдесят восьмой, девяносто пятый или две тысячи двадцать шестой — в мире записываются сотни тысяч музыкальных треков, и девяносто пять процентов из них оказываются проходными, вторичными или просто скучными. "
                    "Разница лишь в том, что по отношению к прошлому время уже провело безжалостную генеральную уборку: все слабые и проходные песни восьмидесятых и девяностых просто стерлись из ротации и забылись. "
                    "До наших дней доплыл только один процент абсолютных шедевров, проверенных миллионами прослушиваний за четверть века. "
                    "А современную культуру мы видим целиком в режиме реального времени — без фильтра истории, когда рядом с будущим шедевром в ленте лежат тысячи случайных экспериментов."
                ),
            },
            {
                "subtitle": "Глава 3. Как находить будущую классику уже сегодня",
                "text": (
                    "Из этого мысленного эксперимента следует очень вдохновляющий вывод: прямо сейчас в мире создается ничуть не меньше выдающейся музыки и глубоких идей, чем в любую легендарную эпоху прошлого. "
                    "Более того, благодаря доступности студийных технологий независимые музыканты из любой точки Земли сегодня создают треки такого качества, которое раньше было доступно только гигантским лейблам. "
                    "А задача умного радиокуратора — работать тем самым фильтром времени в прямом эфире, отбирая для вас звучание, которое останется в памяти надолго."
                ),
            },
        ],
    },
    {
        "id": "mind_simulation",
        "title": "Гипотеза вычислительной Вселенной и квантовая оптимизация",
        "chapters": [
            {
                "subtitle": "Глава 1. Задача для архитектора реальности",
                "text": (
                    "Представьте себе необычный инженерный мысленный эксперимент: допустим, вам поручили спроектировать колоссальную виртуальную Вселенную с триллионами звезд, планет и сложных физических взаимодействий. "
                    "При этом какими бы мощными ни были ваши квантовые серверы, их вычислительный ресурс все равно конечен, а симуляция должна работать плавно и без зависаний. "
                    "Какие два главных архитектурных правила ввел бы любой опытный разработчик движков, чтобы система не рухнула от перегрузки? "
                    "Во-первых, он бы жестко ограничил максимальную скорость перемещения любых объектов и сигналов в пространстве, чтобы процессор успевал синхронизировать события между соседними секторами. "
                    "А во-вторых, он бы никогда не тратил ресурсы на детальную прорисовку каждого отдельного атома там, где на него прямо сейчас никто не смотрит."
                ),
            },
            {
                "subtitle": "Глава 2. Скорость света и ленивый рендеринг в квантовой физике",
                "text": (
                    "Самое интригующее начинается, когда мы сопоставляем эти программистские приемы с реальными законами фундаментальной физики нашего мира. "
                    "В теории относительности Эйнштейна скорость света в вакууме выступает абсолютным, непреодолимым пределом скорости передачи любой информации и материи во Вселенной — точь-в-точь как максимальная тактовая частота обновления пространственной сетки. "
                    "А в квантовой механике двухщелевой эксперимент показывает еще более поразительную картину: пока за электроном или фотоном не ведется прямое измерение, он не имеет точной координаты в пространстве и ведет себя как волна вероятностей. "
                    "Как только в систему включается детектор или наблюдатель, волновая функция мгновенно схлопывается, и частица обретает конкретную точку в реальности. "
                    "В программировании трехмерной графики этот метод называется ленивым рендерингом или отсечением невидимых поверхностей."
                ),
            },
            {
                "subtitle": "Глава 3. Информационная природа законов природы",
                "text": (
                    "Конечно, большинство физиков подчеркивают, что это еще не доказывает, будто мы живем внутри чьей-то компьютерной программы в буквальном смысле. "
                    "Но это убедительно показывает нечто не менее глубокое: в самом фундаменте нашего мироздания лежат не твердые неделимые шарики материи, а чистая математика, информация и законы оптимального распределения энергии. "
                    "И изучая архитектуру компьютеров и алгоритмов, человечество неожиданно начинает лучше понимать язык самой Вселенной."
                ),
            },
        ],
    },
]


def clean_html(raw_text: str) -> str:
    if not raw_text:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw_text)
    decoded = html.unescape(no_tags)
    decoded = re.sub(r"Читать далее\s*→?|Read more\s*→?|Continue reading.*", "", decoded, flags=re.IGNORECASE)
    decoded = re.sub(r"The post .* appeared first on .*", "", decoded, flags=re.IGNORECASE)
    decoded = re.sub(r"https?://\S+", "", decoded)
    decoded = re.sub(r"\s+-\s+[A-Za-zА-Яа-я0-9.\s]+$", "", decoded)
    decoded = re.sub(r"\s+", " ", decoded).strip()
    return decoded


class InfoHarvester:
    def __init__(self, state_store: Dict[str, Any]):
        self.state = state_store
        existing_feeds = self.state.get("rss_feeds", [])
        old_feed_ids = {
            "world_economy",
            "dw_world",
            "bbc_world",
            "nplus1_science",
            "habr_tech",
            "kleine_graz",
            "orf_steiermark",
            "orf_austria",
        }
        if (
            not existing_feeds
            or any(f.get("category") in ("styria", "austria") for f in existing_feeds)
            or any(f.get("id") in old_feed_ids for f in existing_feeds)
        ):
            self.state["rss_feeds"] = DEFAULT_RSS_FEEDS

        if "used_news_ids" not in self.state:
            self.state["used_news_ids"] = []
        if "used_ent_ids" not in self.state:
            self.state["used_ent_ids"] = []
        if "used_mind_ids" not in self.state:
            self.state["used_mind_ids"] = []

        self._news_cache: List[Dict[str, Any]] = []
        self._last_rss_fetch: float = 0.0
        self._translation_cache: Dict[str, str] = {}
        self._deep_article_cache: Dict[str, str] = {}

    def translate_to_ru(self, text: str) -> str:
        if not text:
            return ""
        if text in self._translation_cache:
            return self._translation_cache[text]
        try:
            resp = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={
                    "client": "gtx",
                    "sl": "auto",
                    "tl": "ru",
                    "dt": "t",
                    "q": text,
                },
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json()
                translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
                if translated:
                    self._translation_cache[text] = translated
                    return translated
        except Exception:
            pass
        return text

    def fetch_deep_article_parts_ru(self, url: str, fallback_summary_ru: str) -> List[str]:
        if not url:
            return [fallback_summary_ru] if fallback_summary_ru else []
        if url in self._deep_article_cache:
            cached = self._deep_article_cache[url]
            return cached.split(" ||| ") if " ||| " in cached else [cached]

        try:
            resp = requests.get(
                url,
                timeout=5.0,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                raw_paras = re.findall(r"<p[^>]*>(.*?)</p>", resp.text, flags=re.DOTALL | re.IGNORECASE)
                clean_paras: List[str] = []
                junk_markers = (
                    "javascript",
                    "skip to",
                    "cookie",
                    "privacy policy",
                    "all rights reserved",
                    "sign up",
                    "newsletter",
                    "register now",
                    "get your pass",
                    "image:",
                    "advertisement",
                    "follow us",
                    "read more:",
                    "share on",
                    "share this",
                    "news source:",
                    "click here",
                    "subscribe",
                )
                for rp in raw_paras:
                    txt = clean_html(rp)
                    if 70 <= len(txt) <= 650 and not any(jm in txt.lower() for jm in junk_markers):
                        words_cnt = len(txt.split())
                        ends_ok = txt.rstrip()[-1:] in ".!?\"»”'"
                        no_nav = "|" not in txt and "｜" not in txt and "»" != txt[:1]
                        if words_cnt >= 12 and ends_ok and no_nav and not RUSSIA_CIS_STOP_REGEX.search(txt):
                            clean_paras.append(txt)
                    if len(clean_paras) >= 6:
                        break

                if len(clean_paras) >= 4:
                    mid = len(clean_paras) // 2
                    block1_en = " ".join(clean_paras[:mid])
                    block2_en = " ".join(clean_paras[mid:])
                    tr1 = self.translate_to_ru(block1_en).strip()
                    tr2 = self.translate_to_ru(block2_en).strip()
                    if tr1 and tr2:
                        self._deep_article_cache[url] = f"{tr1} ||| {tr2}"
                        return [tr1, tr2]
                elif len(clean_paras) >= 2:
                    joined_en = " ".join(clean_paras)
                    tr = self.translate_to_ru(joined_en).strip()
                    if len(tr) > len(fallback_summary_ru) + 40:
                        self._deep_article_cache[url] = tr
                        return [tr]
        except Exception:
            pass

        return [fallback_summary_ru] if fallback_summary_ru else []

    def _fetch_single_feed(self, feed_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
        url = feed_cfg.get("url")
        if not url:
            return []
        lang = feed_cfg.get("lang", "en")
        category = feed_cfg.get("category", "world")
        feed_items: List[Dict[str, Any]] = []

        try:
            parsed = feedparser.parse(url)
            for entry in parsed.entries[:10]:
                raw_title = clean_html(getattr(entry, "title", ""))
                if not raw_title or len(raw_title) < 12:
                    continue

                raw_summary = getattr(entry, "summary", "") or getattr(entry, "description", "")
                clean_sum = "" if "news.google.com" in url else clean_html(raw_summary)

                if RUSSIA_CIS_STOP_REGEX.search(raw_title) or RUSSIA_CIS_STOP_REGEX.search(clean_sum):
                    continue

                if clean_sum.startswith(raw_title[:30]):
                    clean_sum = clean_sum[len(raw_title):].strip(" -—.")

                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_sum) if len(s.strip()) > 15]
                rich_summary = " ".join(sentences[:4]).strip()
                if len(rich_summary) > 550:
                    rich_summary = rich_summary[:547].rsplit(" ", 1)[0] + "..."

                uid = hashlib.md5(raw_title.encode("utf-8")).hexdigest()[:12]

                if lang != "ru":
                    if rich_summary:
                        combined = f"{raw_title} ||| {rich_summary}"
                        translated_combined = self.translate_to_ru(combined)
                        if "|||" in translated_combined:
                            parts = translated_combined.split("|||", 1)
                            title_ru = parts[0].strip()
                            summary_ru = parts[1].strip()
                        else:
                            title_ru = self.translate_to_ru(raw_title)
                            summary_ru = self.translate_to_ru(rich_summary)
                    else:
                        title_ru = self.translate_to_ru(raw_title)
                        summary_ru = ""
                else:
                    title_ru = raw_title
                    summary_ru = rich_summary

                if RUSSIA_CIS_STOP_REGEX.search(title_ru) or RUSSIA_CIS_STOP_REGEX.search(summary_ru):
                    continue

                feed_items.append(
                    {
                        "id": uid,
                        "title": title_ru,
                        "summary": summary_ru,
                        "source": feed_cfg.get("name", "Global Feed"),
                        "category": category,
                        "link": getattr(entry, "link", ""),
                    }
                )
        except Exception:
            pass
        return feed_items

    def refresh_news(self, force: bool = False) -> List[Dict[str, Any]]:
        now = time.time()
        if not force and self._news_cache and (now - self._last_rss_fetch) < 480:
            return self._news_cache

        feeds = [f for f in self.state.get("rss_feeds", DEFAULT_RSS_FEEDS) if f.get("enabled", True)]
        items: List[Dict[str, Any]] = []

        with ThreadPoolExecutor(max_workers=5) as pool:
            results = list(pool.map(self._fetch_single_feed, feeds))
            for res in results:
                items.extend(res)

        if items:
            self._news_cache = items
            self._last_rss_fetch = now
        return self._news_cache

    def get_unused_news_count(self) -> int:
        all_news = self.refresh_news()
        used_ids = set(self.state.get("used_news_ids", []))
        return sum(1 for n in all_news if n["id"] not in used_ids)

    def pick_global_news_bundle(self, categories: Optional[List[str]] = None, count: int = 3) -> List[Dict[str, Any]]:
        all_news = self.refresh_news()
        used_ids = set(self.state.get("used_news_ids", []))
        unused = [n for n in all_news if n["id"] not in used_ids]

        if len(unused) < count:
            self.state["used_news_ids"] = self.state["used_news_ids"][-10:]
            used_ids = set(self.state["used_news_ids"])
            unused = [n for n in all_news if n["id"] not in used_ids] or all_news

        if categories:
            filtered = [n for n in unused if n["category"] in categories]
            if len(filtered) >= 2:
                unused = filtered

        chosen: List[Dict[str, Any]] = []
        by_source: Dict[str, List[Dict[str, Any]]] = {}
        for n in unused:
            by_source.setdefault(n.get("source", "Global"), []).append(n)

        while len(chosen) < count:
            added_in_round = False
            for src_key, src_list in list(by_source.items()):
                if src_list and len(chosen) < count:
                    pick = dict(src_list.pop(0))
                    chosen.append(pick)
                    added_in_round = True
            if not added_in_round:
                break

        def _enrich(item: Dict[str, Any]) -> Dict[str, Any]:
            deep_parts = self.fetch_deep_article_parts_ru(item.get("link", ""), item.get("summary", ""))
            item["deep_parts"] = deep_parts
            item["deep_body"] = " ".join(deep_parts)
            return item

        with ThreadPoolExecutor(max_workers=4) as pool:
            chosen = list(pool.map(_enrich, chosen))

        for item in chosen:
            self.state["used_news_ids"].append(item["id"])
        if len(self.state["used_news_ids"]) > 250:
            self.state["used_news_ids"] = self.state["used_news_ids"][-250:]

        return chosen

    def translate_to_en(self, text: str) -> str:
        if not text:
            return ""
        cache_key = f"en::{text}"
        if cache_key in self._translation_cache:
            return self._translation_cache[cache_key]
        try:
            resp = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={
                    "client": "gtx",
                    "sl": "auto",
                    "tl": "en",
                    "dt": "t",
                    "q": text,
                },
                timeout=4.5,
            )
            if resp.status_code == 200:
                data = resp.json()
                translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
                if translated:
                    self._translation_cache[cache_key] = translated
                    return translated
        except Exception:
            pass
        return text

    def pick_custom_news_bundle(self, custom_query: str, count: int = 2) -> List[Dict[str, Any]]:
        clean_q = (custom_query or "").strip()
        if not clean_q:
            return self.pick_global_news_bundle(count=count)

        used_ids = set(self.state.get("used_news_ids", []))
        sub_queries = [s.strip() for s in re.split(r"[,;/|]+", clean_q) if len(s.strip()) >= 2] or [clean_q]
        random.shuffle(sub_queries)

        candidates: List[Dict[str, Any]] = []
        for sq in sub_queries[:3]:
            sq_en = self.translate_to_en(sq)
            q_encoded = urllib.parse.quote(sq_en)
            rss_urls = [
                f"https://www.bing.com/news/search?q={q_encoded}&format=rss&setlang=en-US",
                f"https://news.google.com/rss/search?q={q_encoded}&hl=en-US&gl=US&ceid=US:en",
            ]
            for r_url in rss_urls:
                try:
                    parsed = feedparser.parse(r_url)
                    for entry in parsed.entries[:12]:
                        raw_title = clean_html(getattr(entry, "title", ""))
                        if not raw_title or len(raw_title) < 15:
                            continue
                        # Убираем хвост вида " - Source Name" в заголовках Google News
                        src_name = f"News: {sq}"
                        if " - " in raw_title and "news.google.com" in r_url:
                            parts_t = raw_title.rsplit(" - ", 1)
                            if len(parts_t[1]) < 35:
                                raw_title = parts_t[0].strip()
                                src_name = parts_t[1].strip()

                        raw_desc = clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
                        if "news.google.com" in r_url:
                            raw_desc = ""

                        if RUSSIA_CIS_STOP_REGEX.search(raw_title) or RUSSIA_CIS_STOP_REGEX.search(raw_desc):
                            continue

                        uid = "cnews_" + hashlib.md5(raw_title.encode("utf-8")).hexdigest()[:12]
                        if uid in used_ids or any(c["id"] == uid for c in candidates):
                            continue

                        lnk = getattr(entry, "link", "")
                        if "bing.com/news/apiclick" in lnk:
                            qs = urllib.parse.parse_qs(urllib.parse.urlparse(lnk).query)
                            lnk = qs.get("url", [lnk])[0]

                        speak_source = src_name != f"News: {sq}"
                        if not speak_source:
                            domain = urllib.parse.urlparse(lnk).netloc.replace("www.", "")
                            src_name = domain or "Мировая пресса"

                        candidates.append(
                            {
                                "id": uid,
                                "raw_title": raw_title,
                                "raw_desc": raw_desc,
                                "source": src_name,
                                "speak_source": speak_source,
                                "category": "custom_news",
                                "link": lnk,
                            }
                        )
                        if len(candidates) >= count * 3:
                            break
                except Exception:
                    continue
                if len(candidates) >= count * 2:
                    break

        if not candidates:
            return self.pick_global_news_bundle(count=count)

        # Сначала пробуем статьи с прямыми ссылками (Bing), затем остальные;
        # берем только те, где удалось извлечь содержательный текст, а не один заголовок.
        candidates.sort(key=lambda c: 0 if "news.google.com" not in c["link"] else 1)
        enriched_list: List[Dict[str, Any]] = []
        weak_list: List[Dict[str, Any]] = []
        for item in candidates[: count * 4]:
            if len(enriched_list) >= count:
                break
            title_ru = self.translate_to_ru(item["raw_title"])
            sum_ru = self.translate_to_ru(item["raw_desc"]) if item["raw_desc"] else ""
            deep_parts = self.fetch_deep_article_parts_ru(item["link"], sum_ru)
            deep_parts = [p for p in deep_parts if p and p.strip() != title_ru.strip()]
            entry_obj = {
                "id": item["id"],
                "title": title_ru,
                "summary": sum_ru,
                "deep_parts": deep_parts,
                "deep_body": " ".join(deep_parts),
                "source": item["source"],
                "speak_source": item.get("speak_source", True),
                "category": "world",
                "link": item["link"],
            }
            self.state.setdefault("used_news_ids", []).append(item["id"])
            if len(entry_obj["deep_body"]) >= 350:
                enriched_list.append(entry_obj)
            elif entry_obj["deep_body"]:
                weak_list.append(entry_obj)

        if len(enriched_list) < count:
            enriched_list.extend(weak_list[: count - len(enriched_list)])

        if len(self.state["used_news_ids"]) > 250:
            self.state["used_news_ids"] = self.state["used_news_ids"][-250:]

        if not enriched_list:
            return self.pick_global_news_bundle(count=count)
        return enriched_list

    def _fetch_live_wiki_topic(
        self,
        categories: List[str],
        used_ids: set[str],
        prefix: str,
    ) -> Optional[Dict[str, Any]]:
        headers = {"User-Agent": WIKI_USER_AGENT}
        shuffled_cats = list(categories)
        random.shuffle(shuffled_cats)

        for cat in shuffled_cats[:3]:
            try:
                r = requests.get(
                    "https://ru.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "categorymembers",
                        "cmtitle": cat,
                        "cmtype": "page",
                        "cmlimit": 100,
                        "format": "json",
                    },
                    headers=headers,
                    timeout=4.5,
                )
                if r.status_code != 200:
                    continue
                members = r.json().get("query", {}).get("categorymembers", [])
                candidates = [
                    m for m in members
                    if f"{prefix}_{m.get('pageid')}" not in used_ids
                    and not any(skip in m.get("title", "").lower() for skip in ("список", "категория", "шаблон"))
                ]
                if not candidates:
                    continue
                random.shuffle(candidates)

                for cand in candidates[:5]:
                    title = cand["title"]
                    uid = f"{prefix}_{cand['pageid']}"
                    ext_r = requests.get(
                        "https://ru.wikipedia.org/w/api.php",
                        params={
                            "action": "query",
                            "prop": "extracts",
                            "explaintext": 1,
                            "titles": title,
                            "format": "json",
                        },
                        headers=headers,
                        timeout=4.5,
                    )
                    if ext_r.status_code != 200:
                        continue
                    pages = ext_r.json().get("query", {}).get("pages", {})
                    raw_extract = next(iter(pages.values()), {}).get("extract", "")
                    if not raw_extract or len(raw_extract) < 550:
                        continue
                    if RUSSIA_CIS_STOP_REGEX.search(raw_extract[:1500]):
                        continue

                    # Отрезаем служебные подвалы статьи
                    for stop_hdr in ("== См. также", "== Примечания", "== Литература", "== Ссылки", "== Источники"):
                        if stop_hdr in raw_extract:
                            raw_extract = raw_extract.split(stop_hdr, 1)[0]

                    paras: List[str] = []
                    for line in raw_extract.split("\n"):
                        line = line.strip()
                        if not line or line.startswith("="):
                            continue
                        # Убираем словарные скобки с этимологией в первом предложении
                        line = re.sub(r"\([^()]{1,95}(?:англ\.|лат\.|др\.-греч\.|нем\.|фр\.|от\s)[^()]{0,95}\)", "", line)
                        line = re.sub(r"\s{2,}", " ", line).strip()
                        if 110 <= len(line) <= 950:
                            paras.append(line)
                        elif len(line) > 950:
                            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if len(s.strip()) > 20]
                            chunk = " ".join(sents[:5]).strip()
                            if len(chunk) >= 110:
                                paras.append(chunk)
                        if len(paras) >= 6:
                            break

                    if len(paras) < 2:
                        continue

                    if len(paras) >= 3:
                        ch1_text = paras[0]
                        ch2_text = " ".join(paras[1:3]) if len(paras) >= 4 else paras[1]
                        ch3_text = " ".join(paras[3:5]) if len(paras) >= 4 else paras[2]
                        chapters = [
                            {"subtitle": f"Глава 1 · Суть понятия: {title}", "text": ch1_text},
                            {"subtitle": "Глава 2 · Механизм, структура и наблюдения", "text": ch2_text},
                            {"subtitle": "Глава 3 · Контекст, примеры и выводы", "text": ch3_text},
                        ]
                    else:
                        chapters = [
                            {"subtitle": f"Глава 1 · Суть понятия: {title}", "text": paras[0]},
                            {"subtitle": "Глава 2 · Детали и контекст", "text": paras[1]},
                        ]

                    return {
                        "id": uid,
                        "title": title,
                        "chapters": chapters,
                    }
            except Exception:
                continue
        return None

    def pick_entertainment_topic(self) -> Dict[str, Any]:
        used = set(self.state.get("used_ent_ids", []))
        ent_wiki_cats = [
            "Категория:Когнитивные_искажения",
            "Категория:Психологические_эффекты",
            "Категория:Восприятие",
            "Категория:Футурология",
            "Категория:Социальная_психология",
            "Категория:Иллюзии",
        ]
        live_topic = self._fetch_live_wiki_topic(ent_wiki_cats, used, prefix="wiki_ent")
        if live_topic:
            self.state.setdefault("used_ent_ids", []).append(live_topic["id"])
            if len(self.state["used_ent_ids"]) > 300:
                self.state["used_ent_ids"] = self.state["used_ent_ids"][-300:]
            return live_topic

        avail = [t for t in ENTERTAINMENT_TOPICS if t["id"] not in used]
        if not avail:
            self.state["used_ent_ids"] = []
            avail = ENTERTAINMENT_TOPICS
        chosen = random.choice(avail)
        self.state.setdefault("used_ent_ids", []).append(chosen["id"])
        return chosen

    def pick_mind_experiment(self) -> Dict[str, Any]:
        used = set(self.state.get("used_mind_ids", []))
        mind_wiki_cats = [
            "Категория:Мысленные_эксперименты",
            "Категория:Парадоксы",
            "Категория:Философия_сознания",
            "Категория:Теория_игр",
            "Категория:Космология",
        ]
        live_mind = self._fetch_live_wiki_topic(mind_wiki_cats, used, prefix="wiki_mind")
        if live_mind:
            self.state.setdefault("used_mind_ids", []).append(live_mind["id"])
            if len(self.state["used_mind_ids"]) > 300:
                self.state["used_mind_ids"] = self.state["used_mind_ids"][-300:]
            return live_mind

        avail = [t for t in MIND_EXPERIMENTS if t["id"] not in used]
        if not avail:
            self.state["used_mind_ids"] = []
            avail = MIND_EXPERIMENTS
        chosen = random.choice(avail)
        self.state.setdefault("used_mind_ids", []).append(chosen["id"])
        return chosen

    def pick_custom_theme_topic(self, custom_query: str) -> Dict[str, Any]:
        clean_q = (custom_query or "").strip()
        if not clean_q:
            return self.pick_entertainment_topic()

        used = set(self.state.get("used_custom_topic_ids", []))
        headers = {"User-Agent": WIKI_USER_AGENT}

        sub_queries = [s.strip() for s in re.split(r"[,;/|]+", clean_q) if len(s.strip()) >= 2]
        if not sub_queries:
            sub_queries = [clean_q]
        words = [w.strip() for w in clean_q.split() if len(w.strip()) >= 4]
        for w in words:
            if w not in sub_queries:
                sub_queries.append(w)
        random.shuffle(sub_queries)

        for sq in sub_queries[:4]:
            try:
                r = requests.get(
                    "https://ru.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": sq,
                        "srlimit": 35,
                        "format": "json",
                    },
                    headers=headers,
                    timeout=4.5,
                )
                if r.status_code != 200:
                    continue
                hits = r.json().get("query", {}).get("search", [])
                candidates = [
                    h for h in hits
                    if f"wiki_cust_{h.get('pageid')}" not in used
                    and not any(skip in h.get("title", "").lower() for skip in ("список", "категория", "шаблон"))
                ]
                if not candidates:
                    continue
                random.shuffle(candidates[:12])

                for cand in candidates[:6]:
                    title = cand["title"]
                    uid = f"wiki_cust_{cand['pageid']}"
                    ext_r = requests.get(
                        "https://ru.wikipedia.org/w/api.php",
                        params={
                            "action": "query",
                            "prop": "extracts",
                            "explaintext": 1,
                            "titles": title,
                            "format": "json",
                        },
                        headers=headers,
                        timeout=4.5,
                    )
                    if ext_r.status_code != 200:
                        continue
                    pages = ext_r.json().get("query", {}).get("pages", {})
                    raw_extract = next(iter(pages.values()), {}).get("extract", "")
                    if not raw_extract or len(raw_extract) < 500:
                        continue
                    if RUSSIA_CIS_STOP_REGEX.search(raw_extract[:1500]):
                        continue

                    for stop_hdr in ("== См. также", "== Примечания", "== Литература", "== Ссылки", "== Источники"):
                        if stop_hdr in raw_extract:
                            raw_extract = raw_extract.split(stop_hdr, 1)[0]

                    paras: List[str] = []
                    for line in raw_extract.split("\n"):
                        line = line.strip()
                        if not line or line.startswith("="):
                            continue
                        line = re.sub(r"\([^()]{1,95}(?:англ\.|лат\.|др\.-греч\.|нем\.|фр\.|от\s)[^()]{0,95}\)", "", line)
                        line = re.sub(r"\s{2,}", " ", line).strip()
                        if 110 <= len(line) <= 950:
                            paras.append(line)
                        elif len(line) > 950:
                            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if len(s.strip()) > 20]
                            chunk = " ".join(sents[:5]).strip()
                            if len(chunk) >= 110:
                                paras.append(chunk)
                        if len(paras) >= 6:
                            break

                    if len(paras) < 2:
                        continue

                    if len(paras) >= 3:
                        ch1_text = paras[0]
                        ch2_text = " ".join(paras[1:3]) if len(paras) >= 4 else paras[1]
                        ch3_text = " ".join(paras[3:5]) if len(paras) >= 4 else paras[2]
                        chapters = [
                            {"subtitle": f"Глава 1 · Введение и суть: {title}", "text": ch1_text},
                            {"subtitle": "Глава 2 · Ключевые факты и устройство", "text": ch2_text},
                            {"subtitle": "Глава 3 · Контекст, детали и выводы", "text": ch3_text},
                        ]
                    else:
                        chapters = [
                            {"subtitle": f"Глава 1 · Введение и суть: {title}", "text": paras[0]},
                            {"subtitle": "Глава 2 · Детали и контекст", "text": paras[1]},
                        ]

                    self.state.setdefault("used_custom_topic_ids", []).append(uid)
                    if len(self.state["used_custom_topic_ids"]) > 300:
                        self.state["used_custom_topic_ids"] = self.state["used_custom_topic_ids"][-300:]

                    return {
                        "id": uid,
                        "title": title,
                        "custom_theme": clean_q,
                        "chapters": chapters,
                    }
            except Exception:
                continue

        return self.pick_entertainment_topic()
