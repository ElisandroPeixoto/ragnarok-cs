"""The first classes. Their sprites are in assets/sprites/characters/<gender>/jobs/; seed_data.py puts them in the
database and the backend adds the missing ones at startup, so the management panel offers them as soon as the new
version runs (a deploy does not re-seed)."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from core.starter import STARTER_JOB
from models.job_skill_model import JobSkillModel
from models.jobs_model import JobModel
from models.skills_model import SkillModel

# class name -> body sheet name (without the gender)
_SHEETS = {
    "Swordman": "swordman", "Mage": "mage", "Archer": "archer", "Acolyte": "acolyte", "Merchant": "merchant",
    "Thief": "thief", "Gunslinger": "gunslinger", "Ninja": "ninja", "Taekwon Kid": "taekwon_kid",
    "Super Novice": "super_novice",
}

# the catalogue entries (seed_data.py uses them too): until each class has its own skills they start like the Novice
FIRST_CLASSES = {
    name: {"sheet": sheet, "avatar": "", "max_ap": 5, "offset_x": 0, "offset_y": 0, "skills": ["Basic Attack"]}
    for name, sheet in _SHEETS.items()
}


async def add_missing_classes(db: AsyncSession) -> None:
    """At startup: a seeded database gets the classes it does not have yet. Existing ones are left as they are."""
    if await db.get(JobModel, STARTER_JOB) is None:   # not seeded yet: seed_data.py creates everything
        return
    skill_ids = dict((await db.execute(select(SkillModel.name, SkillModel.id))).all())
    for name, data in FIRST_CLASSES.items():
        if await db.get(JobModel, name) is not None:
            continue
        values = dict(data)
        skills = values.pop("skills")
        db.add(JobModel(name=name, **values))
        await db.flush()
        for slot, skill_name in enumerate(skills):
            if skill_name in skill_ids:
                db.add(JobSkillModel(job_name=name, skill_id=skill_ids[skill_name], slot=slot))
    await db.commit()
