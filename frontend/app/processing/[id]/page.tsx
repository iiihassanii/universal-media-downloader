import { redirect } from "next/navigation";
// Analysis and downloads now happen inline on the home page. Old links go home.
export default function Page() { redirect("/"); }
