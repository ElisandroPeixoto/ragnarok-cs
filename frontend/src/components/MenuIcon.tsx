// Google's Material Icons (outlined). Each SVG is imported as text, so only the ones used here are bundled
// and they take the text color of whatever holds them.
import assignment from "@material-design-icons/svg/outlined/assignment.svg?raw";
import autoAwesome from "@material-design-icons/svg/outlined/auto_awesome.svg?raw";
import backpack from "@material-design-icons/svg/outlined/backpack.svg?raw";
import castle from "@material-design-icons/svg/outlined/castle.svg?raw";
import groups from "@material-design-icons/svg/outlined/groups.svg?raw";
import history from "@material-design-icons/svg/outlined/history.svg?raw";
import settings from "@material-design-icons/svg/outlined/settings.svg?raw";
import locationOn from "@material-design-icons/svg/outlined/location_on.svg?raw";
import map from "@material-design-icons/svg/outlined/map.svg?raw";
import menu from "@material-design-icons/svg/outlined/menu.svg?raw";
import menuBook from "@material-design-icons/svg/outlined/menu_book.svg?raw";
import menuOpen from "@material-design-icons/svg/outlined/menu_open.svg?raw";
import person from "@material-design-icons/svg/outlined/person.svg?raw";
import switchAccount from "@material-design-icons/svg/outlined/switch_account.svg?raw";

const ICONS = { assignment, groups, autoAwesome, backpack, castle, history, settings,  locationOn, map, menu, menuBook, menuOpen, person, switchAccount };

export type MenuIconName = keyof typeof ICONS;

export function MenuIcon({ name }: { name: MenuIconName }) {
  return <span className="menu-icon" aria-hidden dangerouslySetInnerHTML={{ __html: ICONS[name] }} />;
}
