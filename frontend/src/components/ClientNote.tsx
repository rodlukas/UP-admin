import type * as React from "react"

import { type ClientType } from "../types/models"

import NoInfo from "./NoInfo"

type Props = {
    /** Poznámka u klienta. */
    note: ClientType["note"]
}

/** Komponenta pro jednotné zobrazení poznámky ke klientovi napříč aplikací. */
const ClientNote: React.FC<Props> = ({ note }) => {
    if (note !== "") {
        return (
            <span data-qa="client_note" data-gdpr>
                {note}
            </span>
        )
    }
    return <NoInfo data-qa="client_note" />
}

export default ClientNote
