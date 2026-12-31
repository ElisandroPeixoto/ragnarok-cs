"""The first classes. Their sprites are in assets/sprites/characters/<gender>/jobs/; seed_data.py puts them in the
database and the backend adds the missing ones at startup, so the management panel offers them as soon as the new
version runs (a deploy does not re-seed)."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from sqlalchemy.future import select
from core.skills import ALL_SKILLS, CLASS_SKILLS
from core.attributes import CLASS_MP, DEFAULT_CLASS_MP
from core.starter import STARTER_JOB
from models.job_skill_model import JobSkillModel
from models.jobs_model import JobModel
from models.skills_model import SkillModel
from models.monster_skill_model import MonsterSkillModel

# class name -> body sheet name (without the gender)
_SHEETS = {
    "Swordman": "swordman", "Mage": "mage", "Archer": "archer", "Acolyte": "acolyte", "Merchant": "merchant",
    "Thief": "thief", "Gunslinger": "gunslinger", "Ninja": "ninja", "Taekwon Kid": "taekwon_kid",
    "Super Novice": "super_novice",
}

# the catalogue entries (seed_data.py uses them too): until each class has its own skills they start like the Novice
FIRST_CLASSES = {
    name: {"sheet": sheet, "avatar": "", "max_ap": 4, "max_mp": CLASS_MP.get(name, DEFAULT_CLASS_MP),
           "offset_x": 0, "offset_y": 0, "skills": ["Basic Attack"]}
    for name, sheet in _SHEETS.items()
}
# the hotkeys follow this order (passives have none)
for _name, _skills in CLASS_SKILLS.items():
    FIRST_CLASSES[_name]["skills"] = ["Basic Attack", *_skills]


# skills that left the game: taken out of a database that still has them
RETIRED_SKILLS = ("Increase SP Recovery",)


async def remove_retired_skills(db: AsyncSession) -> None:
    """At startup. The points a character spent on one come back, as they are counted from the class's skills"""
    ids = (await db.execute(select(SkillModel.id).where(SkillModel.name.in_(RETIRED_SKILLS)))).scalars().all()
    if not ids:
        return
    for model in (JobSkillModel, MonsterSkillModel):
        await db.execute(delete(model).where(model.skill_id.in_(ids)))
    await db.execute(delete(SkillModel).where(SkillModel.id.in_(ids)))
    await db.commit()


async def add_missing_classes(db: AsyncSession) -> None:
    """At startup: a seeded database gets the classes and class skills it does not have yet. Nothing is removed and
    existing rows are left as they are."""
    if await db.get(JobModel, STARTER_JOB) is None:   # not seeded yet: seed_data.py creates everything
        return
    skill_ids = dict((await db.execute(select(SkillModel.name, SkillModel.id))).all())
    for name, data in ALL_SKILLS.items():
        if name not in skill_ids:
            skill = SkillModel(name=name, **data)
            db.add(skill)
            await db.flush()
            skill_ids[name] = skill.id
    for name, data in FIRST_CLASSES.items():
        values = dict(data)
        skills = values.pop("skills")
        if await db.get(JobModel, name) is None:
            db.add(JobModel(name=name, **values))
            await db.flush()
        linked = set((await db.execute(select(JobSkillModel.skill_id).where(JobSkillModel.job_name == name))).scalars())
        for slot, skill_name in enumerate(skills):
            skill_id = skill_ids.get(skill_name)
            if skill_id is not None and skill_id not in linked:
                db.add(JobSkillModel(job_name=name, skill_id=skill_id, slot=slot))
    await db.commit()
